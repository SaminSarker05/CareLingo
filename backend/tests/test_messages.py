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


@pytest.mark.parametrize("language", messages.PHRASES)
def test_every_language_is_complete_and_offline(language, monkeypatch):
    monkeypatch.setattr(messages, "translate", lambda *a: pytest.fail("used the network"))
    assert shape(messages.PHRASES[language]) == shape(messages.PHRASES["en-US"])
    for note in messages.PHRASES["en-US"]["notes"].values():
        for dose in ("500 mg", "1 tablet", "2 capsules", "3 drops"):
            built = messages.build(rx(dosage=dose, instructions=note), language)
            assert built["complete"] and len(built["segments"]) == 1
            spoken = built["segments"][0]["text"]
            assert "Metformin" in spoken and "{" not in spoken
            if language != "en-US":
                assert note not in spoken and dose not in spoken or dose == "500 mg"


def test_failed_translation_is_flagged_and_spoken_in_english(monkeypatch):
    monkeypatch.setattr(messages, "translate", lambda *a: None)
    built = messages.build(rx(instructions="Avoid grapefruit."), "hi-IN")
    assert not built["complete"] and built["missing"] == ["instructions"]
    assert [s["lang"] for s in built["segments"]] == ["hi-IN", "en-US", "hi-IN"]
    assert built["segments"][1]["text"] == "Avoid grapefruit."


def test_guardians_own_translation_wins(monkeypatch):
    monkeypatch.setattr(messages, "translate", lambda *a: pytest.fail("used the network"))
    built = messages.build(rx(instructions="Avoid grapefruit.", instructions_translated="चकोतरा न खाएँ।"), "hi-IN")
    assert built["complete"] and "चकोतरा न खाएँ।" in built["segments"][0]["text"]


def test_braces_in_user_text_are_safe():
    assert "{dose}" in messages.build(rx(medication="{dose}"), "es-ES")["english"]


def test_twiml_speaks_each_segment_twice_and_escapes():
    xml = twilio_provider.twiml([{"lang": "hi-IN", "text": "a < b"}, {"lang": "en-US", "text": "note"}])
    assert xml.count('language="hi-IN"') == 2 and xml.count('language="en-US"') == 2 and "a &lt; b" in xml


def test_twilio_success_and_failure(monkeypatch):
    class Fake:
        def __init__(self, *a): self.calls = self
        def create(self, **k): self.sid = "CA1"; return self
    monkeypatch.setattr(twilio_provider, "Client", Fake)
    assert twilio_provider.place("+1", []) == ("placed", "CA1")
    monkeypatch.setattr(Fake, "create", lambda self, **k: 1 / 0)
    assert twilio_provider.place("+1", []) == ("failed", None)
