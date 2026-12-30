import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from pymongo.errors import DuplicateKeyError

import config
import messages
import schedule
from calls import get_provider
from db import get_db

log = logging.getLogger(__name__)


def call_recipient(recipient: dict, prescription: dict, kind: str, date: str, hhmm: str, now: datetime) -> dict | None:
    """Log the call, then place it. Returns None if this dose was already called."""
    db = get_db()
    entry = {
        "guardian_id": recipient["guardian_id"],
        "recipient_id": recipient["_id"],
        "prescription_id": prescription["_id"],
        "kind": kind,
        "timestamp": now,
        "date": date,
        "scheduled_time": hhmm,
        "medication": prescription["medication"],
        "message": prescription["message"],
        "call_sid": None,
        "status": "preparing",
    }
    try:
        # Inserting first claims the dose: the unique index rejects a second call
        entry["_id"] = db.call_logs.insert_one(entry).inserted_id
    except DuplicateKeyError:
        return None

    if not prescription["message"]["complete"]:
        rebuilt = messages.build(prescription, recipient["language"])
        if rebuilt["complete"]:
            db.prescriptions.update_one({"_id": prescription["_id"]}, {"$set": {"message": rebuilt}})
            entry["message"] = rebuilt

    status, sid = get_provider().place(recipient["phone"], entry["message"]["segments"])
    entry.update(status=status, call_sid=sid, timestamp=datetime.now(timezone.utc) if kind == "test" else now)
    db.call_logs.update_one(
        {"_id": entry["_id"]},
        {"$set": {k: entry[k] for k in ("status", "call_sid", "message", "timestamp")}},
    )
    return entry


def check_and_call(now: datetime | None = None) -> None:
    db = get_db()
    now = now or datetime.now(timezone.utc)
    db.call_logs.update_many(
        {"status": {"$in": ["ringing", "preparing"]}, "timestamp": {"$lt": now - timedelta(seconds=config.RING_SECONDS)}},
        {"$set": {"status": "missed"}},
    )
    for prescription in db.prescriptions.find({"status": "active"}):
        try:
            recipient = db.recipients.find_one({"_id": prescription["recipient_id"]})
            if not recipient:
                continue
            for day, hhmm in schedule.due(prescription, recipient["timezone"], now, config.GRACE_MINUTES):
                call_recipient(recipient, prescription, "scheduled", day.isoformat(), hhmm, now)
        except Exception:
            # One bad record must not stop everyone else's reminders
            log.exception("Reminder check failed for prescription %s", prescription["_id"])


def start_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(check_and_call, "interval", seconds=10, id="reminders", max_instances=1, coalesce=True)
    scheduler.start()
    log.info("Reminder scheduler started (%s calls)", config.CALL_PROVIDER)
    return scheduler
