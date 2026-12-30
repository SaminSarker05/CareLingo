"""Builds the words a patient hears.

The reminder sentence, common doses and common notes are built in for every
language, so they never depend on a translation service. Only other free text is
sent to Google Translate. Anything that can't be translated is spoken in English
by an English voice, and the message is marked incomplete so the guardian knows.
"""
import json
import logging
import re
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import requests
from deep_translator import GoogleTranslator, google

log = logging.getLogger(__name__)

# The library sets no network timeout, so one hung request could block forever. Give it one.
google.requests = SimpleNamespace(get=partial(requests.get, timeout=5))

PHRASES: dict = json.loads((Path(__file__).parent.parent / "shared" / "phrases.json").read_text("utf-8"))
ENGLISH = "en-US"

_GOOGLE = {
    "hi-IN": "hi", "cmn-CN": "zh-CN", "yue-HK": "zh-TW", "arb": "ar", "ta-IN": "ta",
    "vi-VN": "vi", "es-ES": "es", "fr-FR": "fr", "de-DE": "de", "pt-BR": "pt",
    "ko-KR": "ko", "ja-JP": "ja",
}
_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_UNIVERSAL_DOSE = re.compile(r"\d+(\.\d+)? ?(mg|mcg|g|ml|iu|%)?", re.I)
_COUNTED_DOSE = re.compile(r"(\d+)(?: ?(?:-|–|to) ?(\d+))? (tablet|pill|capsule|drop|unit)s?", re.I)
_HALF_TABLET = re.compile(r"(?:1/2|½|0?\.5|half)(?: a)? (?:tablet|pill)s?", re.I)
_ZERO_DOSE = re.compile(r"0+([.,]0+)?(?![\d.,/])")


def valid_dose(dosage: str) -> bool:
    return any(c.isalnum() for c in dosage) and not _ZERO_DOSE.match(dosage)


def translate(value: str, language: str) -> str | None:
    """Free-text translation. Returns None when the service is unavailable."""
    try:
        return GoogleTranslator(source="en", target=_GOOGLE[language]).translate(value) or None
    except Exception as exc:
        log.warning("Translation to %s failed: %s", language, type(exc).__name__)
        return None


def _builtin_dose(dosage: str, language: str) -> str | None:
    dose, local = _THOUSANDS.sub("", dosage.rstrip(". ")), PHRASES[language]
    if _UNIVERSAL_DOSE.fullmatch(dose):
        return dose
    if _HALF_TABLET.fullmatch(dose):
        return local["half_tablet"]
    counted = _COUNTED_DOSE.fullmatch(dose)
    if counted:
        first, last, unit = counted.groups()
        one, many = local["units"][{"pill": "tablet"}.get(unit.lower(), unit.lower())]
        if last:
            return many.replace("{n}", local["range"].replace("{a}", first).replace("{b}", last))
        return (one if int(first) == 1 else many).replace("{n}", first)
    return dose if language == ENGLISH else None


def _same_note(a: str, b: str) -> bool:
    def plain(s): return s.lower().rstrip(".").removeprefix("take it ")
    return plain(a) == plain(b)


def _builtin_note(note: str, language: str) -> str | None:
    if language == ENGLISH:
        return note if note[-1] in ".!?" else note + "."
    return next((PHRASES[language]["notes"][key] for key, phrase in PHRASES[ENGLISH]["notes"].items()
                 if _same_note(note, phrase)), None)


def build(prescription: dict, language: str, previous: dict | None = None) -> dict:
    """-> {language, english, segments: [{lang, text}], parts, complete}

    parts says, for the dose and the note, what the local text is and where it came
    from: builtin, yours (typed by the guardian), google, or missing.
    previous is the medication before an edit; its Google translations are reused
    when the English is unchanged, so an outage can't undo a good translation.
    """
    en, local = PHRASES[ENGLISH], PHRASES[language]
    parts = {}
    for key, builtin in (("dosage", _builtin_dose), ("instructions", _builtin_note)):
        text = prescription.get(key, "")
        if not text:
            continue
        old = (previous or {}).get("message", {})
        old_part = old.get("parts", {}).get(key, {})
        if own := prescription.get(f"{key}_translated"):
            parts[key] = {"text": own, "source": "yours"}
        elif ready := builtin(text, language):
            parts[key] = {"text": ready, "source": "builtin"}
        elif old_part.get("source") == "google" and old.get("language") == language and previous[key] == text:
            parts[key] = old_part
        elif found := translate(text, language):
            parts[key] = {"text": found, "source": "google"}
        else:
            parts[key] = {"text": None, "source": "missing"}

    dose, note = parts["dosage"]["text"], parts.get("instructions", {}).get("text")
    spoken = [
        (language, local["greeting"]),
        (language, local["take"].replace("{med}", prescription["medication"])),
        (language, local["dose"].replace("{dose}", dose)) if dose
        else (ENGLISH, en["dose"].replace("{dose}", prescription["dosage"])),
    ]
    english = [en["greeting"], en["take"].replace("{med}", prescription["medication"]),
               en["dose"].replace("{dose}", prescription["dosage"].rstrip(". "))]
    if "instructions" in parts:
        spoken.append((language, note) if note else (ENGLISH, prescription["instructions"]))
        english.append(_builtin_note(prescription["instructions"], ENGLISH))

    segments: list[dict] = []
    for lang, text in spoken:
        if segments and segments[-1]["lang"] == lang:
            segments[-1]["text"] += " " + text
        else:
            segments.append({"lang": lang, "text": text})
    return {
        "language": language,
        "english": " ".join(english),
        "segments": segments,
        "parts": parts,
        "complete": all(p["source"] != "missing" for p in parts.values()),
    }
