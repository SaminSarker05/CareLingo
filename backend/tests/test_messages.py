import string

import pytest

import messages
from calls import twilio_provider


def rx(**over):
    return {"medication": "Metformin", "dosage": "500 mg", "instructions": "", **over}


def shape(value):
    if isinstance(value, dict):
        return {k: shape(v) for k, v in value.items()}
    return len(value) if isinstance(value, list) else "text"


@pytest.fixture
def no_network(monkeypatch):
    monkeypatch.setattr(messages, "translate", lambda *a: pytest.fail("used the network"))


BUILTIN_DOSES = ["500 mg", "1 tablet", "2 capsules", "3 drops", "1/2 tablet", "0.5 tablet", "half a pill", "1-2 tablets", "10 units"]


@pytest.mark.parametrize("language", messages.PHRASES)
def test_every_language_is_complete_and_offline(language, no_network):
    assert shape(messages.PHRASES[language]) == shape(messages.PHRASES["en-US"])
    for note in messages.PHRASES["en-US"]["notes"].values():
        for dose in BUILTIN_DOSES:
            built = messages.build(rx(dosage=dose, instructions=note), language)
            assert built["complete"] and len(built["segments"]) == 1
            spoken = built["segments"][0]["text"]
            assert "Metformin" in spoken and "{" not in spoken
            if language != "en-US":
                assert note not in spoken
                assert dose == "500 mg" or dose not in spoken


@pytest.mark.parametrize("language", messages.PHRASES)
def test_wording_never_says_eat_or_swallow(language):
    p = messages.PHRASES[language]
    words = " ".join([p["take"], p["dose"], *p["notes"].values()]).lower()
    for oral in ("swallow", "eat ", "drink", "吃", "服用", "食藥", "飲み", "飲む", "드세요", "드실", "복용", "uống", "nehmen", "tome", "tómelo", "prenez", "تناول"):
        assert oral not in words


@pytest.mark.parametrize("dose, spoken", [
    ("1 tablet", "una pastilla"), ("2 tablets.", "2 pastillas"), ("½ tablet", "media pastilla"),
    ("1-2 tablets", "1 a 2 pastillas"), ("1 to 2 pills", "1 a 2 pastillas"), ("1,000 IU", "1000 IU"), ("2.5 ml", "2.5 ml"),
])
def test_doses_in_spanish(dose, spoken, no_network):
    assert messages.build(rx(dosage=dose), "es-ES")["parts"]["dosage"]["text"] == spoken


@pytest.mark.parametrize("dose, ok", [
    ("0 tablets", False), ("0", False), ("0.0 mg", False), (".", False), ("--", False),
    ("0.5 mg", True), ("½ tablet", True), ("10 units", True), ("one tablet", True), ("0.05%", True),
])
def test_impossible_doses_are_rejected(dose, ok):
    assert messages.valid_dose(dose) is ok


def test_failed_translation_is_flagged_and_spoken_in_english(monkeypatch):
    monkeypatch.setattr(messages, "translate", lambda *a: None)
    built = messages.build(rx(dosage="1 puff", instructions="Avoid grapefruit."), "hi-IN")
    assert not built["complete"]
    assert {k: p["source"] for k, p in built["parts"].items()} == {"dosage": "missing", "instructions": "missing"}
    assert [s["lang"] for s in built["segments"]] == ["hi-IN", "en-US"]
    assert built["segments"][1]["text"] == "The dose is 1 puff. Avoid grapefruit."


def test_guardians_own_translation_wins(no_network):
    built = messages.build(rx(instructions="Avoid grapefruit.", instructions_translated="चकोतरा न खाएँ।"), "hi-IN")
    assert built["complete"] and built["parts"]["instructions"]["source"] == "yours"
    assert "चकोतरा न खाएँ।" in built["segments"][0]["text"]


def test_good_google_translation_survives_an_unrelated_edit(monkeypatch):
    before = rx(instructions="Avoid grapefruit.")
    before["message"] = messages.build(before, "hi-IN")
    monkeypatch.setattr(messages, "translate", lambda *a: None)  # Google goes down
    assert messages.build({**before, "medication": "Other"}, "hi-IN", previous=before)["complete"]
    assert not messages.build({**before, "instructions": "Changed."}, "hi-IN", previous=before)["complete"]
    assert not messages.build(before, "es-ES", previous=before)["complete"]


def test_real_translate_sets_a_timeout_and_survives_failure(monkeypatch):
    import requests
    seen = {}
    def fake_send(self, request, **kwargs):
        seen.update(kwargs)
        raise requests.Timeout()
    monkeypatch.undo()
    monkeypatch.setattr(requests.Session, "send", fake_send)
    assert messages.translate("Avoid grapefruit.", "hi-IN") is None
    assert seen["timeout"] == 5


def test_braces_in_user_text_are_safe():
    assert "{dose}" in messages.build(rx(medication="{dose}"), "es-ES")["english"]


def test_twiml_speaks_each_segment_twice_and_escapes():
    xml = twilio_provider.twiml([{"lang": "hi-IN", "text": "a < b"}, {"lang": "en-US", "text": "note"}])
    assert xml.count('language="hi-IN"') == 2 and xml.count('language="en-US"') == 2 and "a &lt; b" in xml


def test_twilio_success_and_failure(monkeypatch):
    class Fake:
        def __init__(self, *a, http_client): self.calls = self; assert http_client.timeout == 10
        def create(self, **k): self.sid = "CA1"; return self
    monkeypatch.setattr(twilio_provider, "Client", Fake)
    assert twilio_provider.place("+1", [], "0" * 24) == ("placed", "CA1", None)
    monkeypatch.setattr(Fake, "create", lambda self, **k: 1 / 0)
    assert twilio_provider.place("+1", [], "0" * 24) == ("failed", None, "Couldn't reach Twilio")


@pytest.mark.parametrize("code, reason", [(21219, "verified in Twilio (error 21219)"), (0, "The number [number] is unverified (error 0)")])
def test_twilio_refusal_says_why_without_logging_the_number(sam, monkeypatch, caplog, code, reason):
    def refuse(self, **k):
        raise twilio_provider.TwilioRestException(400, "/Calls", msg="The number +12125550101 is unverified", code=code)
    monkeypatch.setattr("twilio.rest.api.v2010.account.call.CallList.create", refuse)
    monkeypatch.setattr(twilio_provider.config, "TWILIO_ACCOUNT_SID", "AC1")
    monkeypatch.setattr(twilio_provider.config, "TWILIO_AUTH_TOKEN", "x")
    monkeypatch.setattr("scheduler.get_provider", lambda: twilio_provider)
    response = sam.post(f"/prescriptions/{sam.med(sam.person()).json['_id']}/call")
    assert response.status_code == 502 and reason in response.json["message"]
    assert f"error {code}" in caplog.text and "2125550101" not in caplog.text


def test_twilio_fetches_the_words_from_a_private_link(sam, db, monkeypatch, at):
    sent = {}
    class Accept:
        def __init__(self, *a, **k): self.calls = self
        def create(self, **k): sent.update(k); self.sid = "CA1"; return self
    monkeypatch.setattr(twilio_provider, "Client", Accept)
    monkeypatch.setattr(twilio_provider.config, "PUBLIC_URL", "https://example.test")
    monkeypatch.setattr("scheduler.get_provider", lambda: twilio_provider)
    assert sam.post(f"/prescriptions/{sam.med(sam.person()).json['_id']}/call").json["status"] == "placed"
    assert set(sent) == {"to", "from_", "url"}  # all a trial account may set
    path = sent["url"].removeprefix("https://example.test")
    words = sam.http.post(path)  # no login: Twilio has none
    assert words.status_code == 200 and words.mimetype == "text/xml" and "Metformin" in words.text
    token = path.rsplit("/", 1)[1]
    assert sam.http.post(path[:-3] + "abc").status_code == 404
    assert sam.http.get("/api/recipients", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    login_token = sam.headers["Authorization"].removeprefix("Bearer ")
    assert sam.http.post(f"/api/calls/words/{login_token}").status_code == 404
