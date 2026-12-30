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
    {"medication": ""}, {"dosage": None},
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
    assert eve.get("/calls/ringing").json is None and eve.get("/recipients").json == []


def test_scheduler_rings_once(sam, db):
    person = sam.person()
    sam.med(person)
    backdate(db)
    scheduler.check_and_call(MONDAY_8AM_NY - timedelta(seconds=1))
    assert db.call_logs.count_documents({}) == 0
    for seconds in (0, 10, 20):
        scheduler.check_and_call(MONDAY_8AM_NY + timedelta(seconds=seconds))
    call = db.call_logs.find_one()
    assert db.call_logs.count_documents({}) == 1
    assert (call["status"], call["date"], call["scheduled_time"]) == ("ringing", "2026-01-05", "08:00")
    scheduler.check_and_call(MONDAY_8AM_NY + timedelta(seconds=91))
    assert db.call_logs.find_one()["status"] == "missed" and db.call_logs.count_documents({}) == 1


def test_paused_does_not_ring_and_one_bad_record_does_not_block(sam, db):
    person = sam.person()
    sam.put(f"/prescriptions/{sam.med(person).json['_id']}", status="paused")
    db.prescriptions.insert_one({"status": "active", "recipient_id": ObjectId(person)})  # malformed
    sam.med(person, medication="Good")
    db.prescriptions.update_many({"medication": {"$exists": True}}, {"$set": {"active_since": datetime(2020, 1, 1, tzinfo=UTC)}})
    scheduler.check_and_call(MONDAY_8AM_NY)
    assert [c["medication"] for c in db.call_logs.find()] == ["Good"]


def test_call_now_answer_and_history(sam):
    person = sam.person()
    med = sam.med(person).json["_id"]
    for _ in range(2):  # tests are exempt from the once-per-dose rule
        assert sam.post(f"/prescriptions/{med}/call").status_code == 201
    ringing = sam.get("/calls/ringing").json
    assert ringing["recipient"]["name"] == "Asha" and ringing["message"]["segments"][0]["lang"] == "hi-IN"
    assert ringing["timestamp"].endswith("+00:00")
    assert sam.post(f"/calls/{ringing['_id']}/answer").json["status"] == "answered"
    assert sam.post(f"/calls/{ringing['_id']}/answer").status_code == 409
    second = sam.get("/calls/ringing").json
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


def test_missing_translation_is_retried_at_call_time(sam, monkeypatch):
    working = messages.translate
    monkeypatch.setattr(messages, "translate", lambda *a: None)
    med = sam.med(sam.person(), instructions="Avoid grapefruit.").json
    assert not med["message"]["complete"]
    monkeypatch.setattr(messages, "translate", working)
    assert sam.post(f"/prescriptions/{med['_id']}/call").json["message"]["complete"]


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
