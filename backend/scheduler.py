import logging
import threading
import time
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from pymongo.errors import DuplicateKeyError

import clock
import config
import messages
import schedule
from calls import get_provider
from db import ensure_indexes, get_db

log = logging.getLogger(__name__)

started = False
waiting_for = "startup"  # why it hasn't started yet, shown by /api/health
loaded_at = clock.now()
last_check: datetime | None = None  # when check_and_call last finished, even with errors


def call_recipient(recipient: dict, prescription: dict, kind: str, date: str, hhmm: str) -> dict | None:
    """Log the call, then place it. Returns None if this dose was already called."""
    calls = get_db().call_logs
    entry = {
        "guardian_id": recipient["guardian_id"],
        "recipient_id": recipient["_id"],
        "prescription_id": prescription["_id"],
        "kind": kind,
        "timestamp": clock.now(),
        "date": date,
        "scheduled_time": hhmm,
        "medication": prescription["medication"],
        "message": prescription["message"],
        "call_sid": None,
        "status": "placing",
    }
    try:
        # Inserting first claims the dose: the unique index rejects a second call
        entry["_id"] = calls.insert_one(entry).inserted_id
    except DuplicateKeyError:
        return None
    # Providers report failure instead of raising, so a claim is never left behind by one
    status, sid, error = get_provider().place(recipient["phone"], entry["message"]["segments"], str(entry["_id"]))
    entry.update(status=status, call_sid=sid, error=error)
    calls.update_one({"_id": entry["_id"]}, {"$set": {"status": status, "call_sid": sid, "error": error}})
    return entry


def settle_old_calls(now: datetime) -> None:
    calls = get_db().call_logs
    calls.update_many(
        {"status": "ringing", "shown_at": {"$lt": now - timedelta(seconds=config.RING_SECONDS)}},
        {"$set": {"status": "missed"}},
    )
    calls.update_many(
        {"status": "waiting", "timestamp": {"$lt": now - timedelta(minutes=config.WAIT_MINUTES)}},
        {"$set": {"status": "missed"}},
    )
    # The process died between claiming a dose and recording the outcome
    stuck = {"status": "placing", "timestamp": {"$lt": now - timedelta(seconds=30)}}
    if config.CALL_PROVIDER == "simulated":
        calls.delete_many(stuck)  # nothing rang, so free the dose to be called again
    else:
        calls.update_many(stuck, {"$set": {"status": "failed"}})  # it may have rung; never risk a second dose


def check_and_call() -> None:
    global last_check
    try:
        settle_old_calls(clock.now())
        db = get_db()
        for prescription in db.prescriptions.find({"status": "active"}):
            try:
                recipient = db.recipients.find_one({"_id": prescription["recipient_id"]})
                if not recipient:
                    continue
                for day, hhmm in schedule.due(prescription, recipient["timezone"], clock.now(), config.GRACE_MINUTES):
                    call_recipient(recipient, prescription, "scheduled", day.isoformat(), hhmm)
            except Exception:
                # One bad record must not stop everyone else's reminders
                log.exception("Reminder check failed for prescription %s", prescription["_id"])
    finally:
        last_check = clock.now()


def retry_translations() -> None:
    """Runs apart from the reminder check, so a slow translation service can't delay a call."""
    db = get_db()
    for prescription in db.prescriptions.find({"status": "active", "message.complete": False}).limit(5):
        recipient = db.recipients.find_one({"_id": prescription["recipient_id"]})
        if not recipient:
            continue
        message = messages.build(prescription, recipient["language"], previous=prescription)
        if message["complete"]:
            # Matching the old message means an edit made meanwhile is never overwritten
            db.prescriptions.update_one(
                {"_id": prescription["_id"], "message": prescription["message"]}, {"$set": {"message": message}}
            )


def is_stuck() -> bool:
    return started and (last_check is None or clock.now() - last_check > timedelta(minutes=2))


def is_healthy() -> bool:
    return started and not is_stuck()


def describe() -> dict:
    """Safe to show publicly: error names and codes only."""
    state = "running" if is_healthy() else "stuck" if started else f"waiting: {waiting_for}"
    return {"scheduler": state, "up_seconds": int((clock.now() - loaded_at).total_seconds())}


def start_scheduler() -> None:
    global started, last_check
    scheduler = BackgroundScheduler(timezone="UTC")
    options = {"max_instances": 1, "coalesce": True}
    scheduler.add_job(check_and_call, "interval", seconds=10, id="reminders", **options)
    scheduler.add_job(retry_translations, "interval", minutes=15, id="translations", **options)
    last_check = clock.now()
    scheduler.start()
    started = True
    log.info("Reminder scheduler started (%s calls)", config.CALL_PROVIDER)


def start_when_database_is_ready() -> None:
    """The unique index must exist before any call is placed, so wait for the database, however long it takes."""
    def run():
        global waiting_for
        while True:
            try:
                ensure_indexes()
                break
            except Exception as exc:
                waiting_for = f"database, {type(exc).__name__} {getattr(exc, 'code', None) or ''}".strip()
                log.warning("Waiting for the %s", waiting_for)
                time.sleep(10)
        waiting_for = "scheduler"
        try:
            start_scheduler()
        except Exception as exc:
            waiting_for = f"scheduler, {type(exc).__name__}"
            log.exception("The scheduler could not start")
    threading.Thread(target=run, name="startup", daemon=True).start()
