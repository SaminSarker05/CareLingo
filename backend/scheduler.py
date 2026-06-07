import os
import logging
from datetime import datetime, timezone

from deep_translator import GoogleTranslator
from twilio.rest import Client as TwilioClient
from twilio.twiml.voice_response import VoiceResponse
from apscheduler.schedulers.background import BackgroundScheduler

from db import get_db

log = logging.getLogger(__name__)

# Maps Twilio language codes → Google Translate target codes
_TWILIO_TO_TRANSLATE: dict[str, str] = {
    "en-US": "en",
    "en-GB": "en",
    "hi-IN": "hi",
    "cmn-CN": "zh-CN",
    "yue-HK": "zh-TW",
    "arb": "ar",
    "ta-IN": "ta",
    "vi-VN": "vi",
    "es-ES": "es",
    "fr-FR": "fr",
    "de-DE": "de",
    "pt-BR": "pt",
    "ko-KR": "ko",
    "ja-JP": "ja",
}

_twilio: TwilioClient | None = None


def _get_twilio() -> TwilioClient:
    global _twilio
    if _twilio is None:
        _twilio = TwilioClient(
            os.getenv("TWILIO_ACCOUNT_SID"),
            os.getenv("TWILIO_AUTH_TOKEN"),
        )
    return _twilio


def _translate(text: str, language_code: str) -> str:
    target = _TWILIO_TO_TRANSLATE.get(language_code, "en")
    if target == "en":
        return text
    try:
        return GoogleTranslator(source="en", target=target).translate(text)
    except Exception as exc:
        log.warning("Translation failed for language %s: %s", language_code, exc)
        return text


def _make_call(recipient: dict, prescription: dict) -> tuple[str | None, str]:
    phone = recipient.get("phone", "")
    language = recipient.get("language", "en-US")
    medication = prescription.get("medication", "your medication")
    dosage = prescription.get("dosage", "")

    english_message = (
        f"Hello! It is time to take your medication: {medication}."
        f" Your dosage is {dosage}. Please take it now."
    )
    message = _translate(english_message, language)

    response = VoiceResponse()
    response.say(message, language=language, loop=2)

    from_number = os.getenv("TWILIO_PHONE_NUMBER", "+18885925103")
    try:
        call = _get_twilio().calls.create(
            to=phone,
            from_=from_number,
            twiml=response.to_xml(),
        )
        log.info("Call placed to %s (SID=%s)", phone, call.sid)
        return call.sid, "success"
    except Exception as exc:
        log.error("Call to %s failed: %s", phone, exc)
        return None, "failed"


def check_and_call() -> None:
    db = get_db()
    now = datetime.now(timezone.utc)
    current_day = now.strftime("%A")
    today_str = now.strftime("%Y-%m-%d")

    for prescription in db.prescriptions.find({"status": "active"}):
        for entry in prescription.get("schedule", []):
            if entry.get("day") != current_day:
                continue

            scheduled_time = entry.get("time", "")
            if not scheduled_time:
                continue

            # Only fire within a 1-minute window of the scheduled time
            try:
                h, m = scheduled_time.split(":")
                sched_minutes = int(h) * 60 + int(m)
                now_minutes = now.hour * 60 + now.minute
                if abs(now_minutes - sched_minutes) > 1:
                    continue
            except (ValueError, AttributeError):
                continue

            # Deduplication: skip if a call was already logged today at this time
            if db.call_logs.find_one({
                "prescription_id": prescription["_id"],
                "date": today_str,
                "scheduled_time": scheduled_time,
            }):
                continue

            recipient = db.recipients.find_one({"_id": prescription["recipient_id"]})
            if not recipient:
                continue

            call_sid, status = _make_call(recipient, prescription)

            log_entry = {
                "recipient_id": prescription["recipient_id"],
                "prescription_id": prescription["_id"],
                "timestamp": now,
                "status": status,
                "call_sid": call_sid,
                "day": current_day,
                "scheduled_time": scheduled_time,
                "date": today_str,
            }
            result = db.call_logs.insert_one(log_entry)
            db.recipients.update_one(
                {"_id": prescription["recipient_id"]},
                {"$push": {"call_logs": result.inserted_id}},
            )


def start_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    scheduler.add_job(check_and_call, "interval", minutes=1, id="prescription_check")
    scheduler.start()
    log.info("Prescription reminder scheduler started")
    return scheduler
