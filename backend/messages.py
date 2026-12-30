"""Builds the words a patient hears.

The reminder sentence, common doses and common notes are built in for every
language, so they never depend on a translation service. Only other free text is
sent to Google Translate. Anything that can't be translated is spoken in English
by an English voice, and the message is marked incomplete so the guardian knows.
"""
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from deep_translator import GoogleTranslator

log = logging.getLogger(__name__)

PHRASES: dict = json.loads((Path(__file__).parent.parent / "shared" / "phrases.json").read_text("utf-8"))
ENGLISH = "en-US"

# The library sets no network timeout; waiting on a thread keeps a hung request from stalling calls
_pool = ThreadPoolExecutor(max_workers=2)
_TIMEOUT_SECONDS = 6

_GOOGLE = {
    "hi-IN": "hi", "cmn-CN": "zh-CN", "yue-HK": "zh-TW", "arb": "ar", "ta-IN": "ta",
    "vi-VN": "vi", "es-ES": "es", "fr-FR": "fr", "de-DE": "de", "pt-BR": "pt",
    "ko-KR": "ko", "ja-JP": "ja",
}
_UNIVERSAL_DOSE = re.compile(r"[\d.,/ ]+(mg|mcg|g|ml|iu|%)?", re.I)
_COUNTED_DOSE = re.compile(r"(\d+) (tablet|capsule|drop)s?", re.I)


def translate(value: str, language: str) -> str | None:
    """Free-text translation. Returns None when the service is unavailable."""
    try:
        job = _pool.submit(GoogleTranslator(source="en", target=_GOOGLE[language]).translate, value)
        return job.result(timeout=_TIMEOUT_SECONDS) or None
    except Exception as exc:
        log.warning("Translation to %s failed: %s", language, type(exc).__name__)
        return None


def _dose(dosage: str, language: str) -> str | None:
    if language == ENGLISH or _UNIVERSAL_DOSE.fullmatch(dosage):
        return dosage
    counted = _COUNTED_DOSE.fullmatch(dosage)
    if counted:
        n = int(counted[1])
        forms = PHRASES[language]["units"][counted[2].lower()]
        return forms[0 if n == 1 else 1].format(n=n)
    return translate(dosage, language)


def _note(note: str, language: str) -> str | None:
    if language == ENGLISH:
        return note
    for key, phrase in PHRASES[ENGLISH]["notes"].items():
        if note.rstrip(".").lower() == phrase.rstrip(".").lower():
            return PHRASES[language]["notes"][key]
    return translate(note, language)


def build(prescription: dict, language: str) -> dict:
    """-> {english, segments: [{lang, text}], complete}"""
    med, dosage = prescription["medication"], prescription["dosage"]
    note, own_note = prescription.get("instructions", ""), prescription.get("instructions_translated", "")
    own_dose = prescription.get("dosage_translated", "")
    en, local = PHRASES[ENGLISH], PHRASES[language]

    english = [en["greeting"], en["take"].replace("{med}", med), en["dose"].replace("{dose}", dosage), note, en["close"]]
    dose_local = own_dose or _dose(dosage, language)
    note_local = (own_note or _note(note, language)) if note else ""

    parts = [
        (language, local["greeting"]),
        (language, local["take"].replace("{med}", med)),
        (language, local["dose"].replace("{dose}", dose_local)) if dose_local
        else (ENGLISH, en["dose"].replace("{dose}", dosage)),
        (language, note_local) if note_local is not None else (ENGLISH, note),
        (language, local["close"]),
    ]
    segments: list[dict] = []
    for lang, value in parts:
        if not value:
            continue
        if segments and segments[-1]["lang"] == lang:
            segments[-1]["text"] += " " + value
        else:
            segments.append({"lang": lang, "text": value})
    return {
        "english": " ".join(p for p in english if p),
        "segments": segments,
        "missing": [k for k, v in (("dosage", dose_local), ("instructions", note_local)) if v is None],
        "complete": dose_local is not None and note_local is not None,
    }
