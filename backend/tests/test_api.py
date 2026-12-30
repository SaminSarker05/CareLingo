from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId

import messages
import scheduler
from app import app

UTC = timezone.utc
MONDAY_8AM_NY = datetime(2026, 1, 5, 13, 0, tzinfo=UTC)


def backdate(db):
    db.prescriptions.update_many({}, {"$set": {"active_since": datetime(2020, 1, 1, tzinfo=UTC)}})


def test_register_login(sam):
    assert sam.post("/login", email=" SAM@example.com ", password="password1").status_code == 200
    assert sam.post("/login", email="sam@example.com", password="nope").status_code == 401
    assert sam.post("/login", email={"$gt": ""}, password="x").status_code == 400
    assert sam.post("/register", name="S", email="sam@example.com", password="password1", phone="+12125551234").status_code == 409
    profile = sam.get("/guardians/me").json
    assert profile["name"] == "Sam" and "password_hash" not in profile


def test_requires_login(db):
    client = app.test_client()
    assert client.get("/api/recipients").status_code == 401
    assert client.get("/api/recipients", headers={"Authorization": "Bearer junk"}).status_code == 401


@pytest.mark.parametrize("bad", [
    {"phone": "555-1234"}, {"phone": 5}, {"language": "xx"}, {"language": []}, {"timezone": "Mars/Base"},
    {"timezone": "../etc"}, {"name": " "}, {"name": "x" * 101},
])
def test_person_validation(sam, bad):
    good = {"name": "Asha", "phone": "+12125550101", "language": "hi-IN", "timezone": "UTC"}
    assert sam.post("/recipients", **{**good, **bad}).status_code == 400
    assert sam.put(f"/recipients/{sam.person()}", **bad).status_code == 400


@pytest.mark.parametrize("bad", [
    {"schedule": []}, {"schedule": "x"}, {"schedule": [1]}, {"schedule": [{"day": "Funday", "time": "08:00"}]},
    {"schedule": [{"day": "Monday", "time": "25:00"}]}, {"schedule": [{"day": "Monday", "time": "8am"}]},
    {"medication": ""}, {"dosage": None}, {"dosage": "0 tablets"}, {"dosage": "."},
])
def test_medication_validation(sam, bad):
    person = sam.person()
    med = sam.med(person).json["_id"]
    assert sam.med(person, **bad).status_code == 400
    assert sam.put(f"/prescriptions/{med}", **bad).status_code == 400
    assert sam.put(f"/prescriptions/{med}", status="gone").status_code == 400


def test_duplicate_times_collapse(sam):
    slot = {"day": "Monday", "time": "08:00"}
    assert sam.med(sam.person(), schedule=[slot, slot]).json["schedule"] == [slot]


def test_another_guardian_cannot_reach_anything(sam, eve):
    person = sam.person()
    med = sam.med(person).json["_id"]
    call = sam.post(f"/prescriptions/{med}/call").json["_id"]
    codes = [
        eve.get(f"/recipients/{person}"), eve.put(f"/recipients/{person}", name="x"), eve.delete(f"/recipients/{person}"),
        eve.med(person), eve.put(f"/prescriptions/{med}", status="done"), eve.delete(f"/prescriptions/{med}"),
        eve.post(f"/prescriptions/{med}/call"), eve.get(f"/calls/recipient/{person}"),
    ]
    assert {r.status_code for r in codes} == {404}
    assert eve.post(f"/calls/{call}/answer").status_code == 409
    assert eve.post("/calls/next").json is None and eve.get("/recipients").json == []


def test_scheduler_rings_once(sam, db, at):
    sam.med(sam.person())
    backdate(db)
    at(MONDAY_8AM_NY - timedelta(seconds=1))
    scheduler.check_and_call()
    assert db.call_logs.count_documents({}) == 0
    for seconds in (0, 10, 20):
        at(MONDAY_8AM_NY + timedelta(seconds=seconds))
        scheduler.check_and_call()
    call = db.call_logs.find_one()
    assert db.call_logs.count_documents({}) == 1
    assert (call["status"], call["date"], call["scheduled_time"]) == ("waiting", "2026-01-05", "08:00")


def test_unseen_call_is_missed_after_ten_minutes(sam, db, at):
    sam.med(sam.person())
    backdate(db)
    at(MONDAY_8AM_NY)
    scheduler.check_and_call()
    for minutes, status in ((9, "waiting"), (11, "missed")):
        at(MONDAY_8AM_NY + timedelta(minutes=minutes))
        scheduler.check_and_call()
        assert db.call_logs.find_one()["status"] == status
    assert db.call_logs.count_documents({}) == 1


def test_doses_due_together_each_get_their_full_ring(sam, db, at):
    person = sam.person()
    for name in ("One", "Two", "Three"):
        sam.med(person, medication=name)
    backdate(db)
    at(MONDAY_8AM_NY)
    scheduler.check_and_call()
    heard = []
    for turn in range(3):
        at(MONDAY_8AM_NY + timedelta(minutes=2 * turn, seconds=5))  # each call takes two minutes
        scheduler.check_and_call()
        call = sam.post("/calls/next").json
        assert sam.post("/calls/next").json["_id"] == call["_id"]  # still the same one ringing
        assert sam.post(f"/calls/{call['_id']}/answer").status_code == 200
        heard.append(call["medication"])
    assert sorted(heard) == ["One", "Three", "Two"] and sam.post("/calls/next").json is None


def test_ringing_call_is_missed_after_ninety_seconds(sam, db, at):
    med = sam.med(sam.person()).json["_id"]
    at(MONDAY_8AM_NY)
    sam.post(f"/prescriptions/{med}/call")
    call = sam.post("/calls/next").json
    at(MONDAY_8AM_NY + timedelta(seconds=91))
    assert sam.post("/calls/next").json is None
    scheduler.check_and_call()
    assert db.call_logs.find_one()["status"] == "missed"
    assert sam.post(f"/calls/{call['_id']}/answer").status_code == 409


def test_dose_is_called_again_if_the_server_died_while_placing_it(sam, db, at):
    sam.med(sam.person())
    backdate(db)
    at(MONDAY_8AM_NY)
    scheduler.check_and_call()
    db.call_logs.update_one({}, {"$set": {"status": "placing"}})
    at(MONDAY_8AM_NY + timedelta(seconds=40))
    scheduler.check_and_call()
    assert [c["status"] for c in db.call_logs.find()] == ["waiting"]


def test_paused_does_not_ring_and_one_bad_record_does_not_block(sam, db, at):
    person = sam.person()
    sam.put(f"/prescriptions/{sam.med(person).json['_id']}", status="paused")
    db.prescriptions.insert_one({"status": "active", "recipient_id": ObjectId(person)})  # malformed
    sam.med(person, medication="Good")
    backdate(db)
    db.prescriptions.update_one({"medication": {"$exists": False}}, {"$unset": {"active_since": 1}})
    at(MONDAY_8AM_NY)
    scheduler.check_and_call()
    assert [c["medication"] for c in db.call_logs.find()] == ["Good"]


@pytest.mark.parametrize("change", ["resume", "reschedule", "timezone"])
def test_changes_never_ring_for_an_earlier_dose(sam, db, at, change):
    at(MONDAY_8AM_NY - timedelta(days=30))
    person = sam.person()
    med = sam.med(person, schedule=[{"day": "Monday", "time": "09:00"}] if change == "reschedule" else
                  [{"day": "Monday", "time": "08:00"}]).json["_id"]
    if change == "resume":
        sam.put(f"/prescriptions/{med}", status="paused")
    if change == "timezone":
        sam.put(f"/recipients/{person}", timezone="America/Los_Angeles")
    at(MONDAY_8AM_NY + timedelta(minutes=5))  # 08:05 in New York
    if change == "resume":
        sam.put(f"/prescriptions/{med}", status="active")
    if change == "reschedule":
        sam.put(f"/prescriptions/{med}", schedule=[{"day": "Monday", "time": "08:00"}])
    if change == "timezone":
        sam.put(f"/recipients/{person}", timezone="America/New_York")
    scheduler.check_and_call()
    assert db.call_logs.count_documents({}) == 0
    at(MONDAY_8AM_NY + timedelta(days=7))
    scheduler.check_and_call()
    assert db.call_logs.count_documents({}) == 1


def test_call_now_answer_and_history(sam):
    person = sam.person()
    med = sam.med(person).json["_id"]
    for _ in range(2):  # tests are exempt from the once-per-dose rule
        assert sam.post(f"/prescriptions/{med}/call").status_code == 201
    ringing = sam.post("/calls/next").json
    assert ringing["recipient"]["name"] == "Asha" and ringing["message"]["segments"][0]["lang"] == "hi-IN"
    assert ringing["timestamp"].endswith("+00:00")
    assert sam.post(f"/calls/{ringing['_id']}/answer").json["status"] == "answered"
    assert sam.post(f"/calls/{ringing['_id']}/answer").status_code == 409
    second = sam.post("/calls/next").json
    assert sam.post(f"/calls/{second['_id']}/decline").json["status"] == "missed"
    assert [c["status"] for c in sam.get(f"/calls/recipient/{person}").json] == ["missed", "answered"]


def test_language_change_rebuilds_messages(sam):
    person = sam.person()
    sam.med(person, instructions="Avoid grapefruit.", instructions_translated="हिन्दी")
    sam.put(f"/recipients/{person}", language="es-ES")
    message = sam.get(f"/recipients/{person}").json["prescriptions"][0]["message"]
    assert message["segments"][0]["lang"] == "es-ES" and "हिन्दी" not in message["segments"][0]["text"]


def test_editing_note_drops_stale_translation(sam):
    med = sam.med(sam.person(), instructions="Old.", instructions_translated="पुराना").json["_id"]
    updated = sam.put(f"/prescriptions/{med}", instructions="New.").json
    assert "पुराना" not in str(updated["message"]) and "<hi-IN:New.>" in str(updated["message"])


def test_missing_translation_is_retried_without_undoing_an_edit(sam, db, monkeypatch):
    working = messages.translate
    monkeypatch.setattr(messages, "translate", lambda *a: None)
    med = sam.med(sam.person(), instructions="Avoid grapefruit.").json["_id"]
    scheduler.retry_translations()
    assert not db.prescriptions.find_one()["message"]["complete"]

    def edited_meanwhile(value, language):
        monkeypatch.setattr(messages, "translate", working)
        sam.put(f"/prescriptions/{med}", dosage="250 mg")
        return "old"
    monkeypatch.setattr(messages, "translate", edited_meanwhile)
    scheduler.retry_translations()
    assert "250 mg" in db.prescriptions.find_one()["message"]["english"]

    db.prescriptions.update_one({}, {"$set": {"message.complete": False, "message.parts.instructions.source": "missing"}})
    scheduler.retry_translations()
    assert db.prescriptions.find_one()["message"]["complete"]


def test_delete_cascades(sam, db):
    person = sam.person()
    med = sam.med(person).json["_id"]
    sam.post(f"/prescriptions/{med}/call")
    assert sam.delete(f"/recipients/{person}").status_code == 200
    assert db.prescriptions.count_documents({}) == db.call_logs.count_documents({}) == 0


def test_bad_ids_and_bodies(sam):
    assert sam.get("/recipients/nope").status_code == 400
    assert sam.http.post("/api/recipients", data="junk", headers=sam.headers).status_code == 400
    assert sam.get("/nothing").status_code == 404


def test_neighbours_get_different_colors(sam):
    for _ in range(3):
        sam.person()
    assert [p["color"] for p in sam.get("/recipients").json] == [0, 1, 2]


def test_limits_and_deleted_account(sam, db, monkeypatch):
    monkeypatch.setattr("config.MAX_PEOPLE", 1)
    monkeypatch.setattr("config.MAX_MEDICATIONS", 1)
    person = sam.person()
    good = {"name": "B", "phone": "+12125550101", "language": "hi-IN", "timezone": "UTC"}
    assert sam.post("/recipients", **good).status_code == 400
    assert sam.med(person).status_code == 201 and sam.med(person).status_code == 400
    db.guardians.delete_many({})
    assert sam.get("/recipients").status_code == 401
