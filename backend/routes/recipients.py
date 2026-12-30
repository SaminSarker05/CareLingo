from datetime import timedelta

from flask import Blueprint, g, jsonify

import clock
import config
import messages
import schedule
import validation as v
from auth import require_auth
from db import get_db
from serialize import to_json

recipient_blueprint = Blueprint("recipients", __name__)


def owned_recipient(recipient_id) -> dict:
    recipient = get_db().recipients.find_one({"_id": v.oid(recipient_id), "guardian_id": g.guardian_id})
    if not recipient:
        raise v.ApiError("Person not found", 404)
    return recipient


def next_color() -> int:
    """One past the newest person's color, so neighbours in the list never match."""
    newest = get_db().recipients.find_one({"guardian_id": g.guardian_id}, sort=[("_id", -1)])
    return newest["color"] + 1 if newest else 0


def _with_summary(recipient: dict) -> dict:
    db, now = get_db(), clock.now()
    prescriptions = list(db.prescriptions.find({"recipient_id": recipient["_id"]}))
    calls = list(db.call_logs.find({"recipient_id": recipient["_id"], "timestamp": {"$gte": now - timedelta(days=8)}}))
    return to_json({
        **recipient,
        "prescriptions": prescriptions,
        "next_dose": schedule.next_dose(prescriptions, recipient["timezone"], now),
        "week": schedule.week(prescriptions, calls, recipient["timezone"], now, config.GRACE_MINUTES),
    })


@recipient_blueprint.get("")
@require_auth
def list_recipients():
    return jsonify([_with_summary(r) for r in get_db().recipients.find({"guardian_id": g.guardian_id}).sort("_id")])


@recipient_blueprint.get("/<recipient_id>")
@require_auth
def get_recipient(recipient_id):
    return jsonify(_with_summary(owned_recipient(recipient_id)))


@recipient_blueprint.post("")
@require_auth
def create_recipient():
    data = v.body()
    if get_db().recipients.count_documents({"guardian_id": g.guardian_id}) >= config.MAX_PEOPLE:
        raise v.ApiError(f"An account can have up to {config.MAX_PEOPLE} people")
    doc = {
        "guardian_id": g.guardian_id,
        "name": v.text(data, "name", "Name"),
        "phone": v.phone(data),
        "language": v.language(data),
        "timezone": v.timezone(data),
        "color": next_color(),
    }
    return jsonify(_id=str(get_db().recipients.insert_one(doc).inserted_id)), 201


@recipient_blueprint.put("/<recipient_id>")
@require_auth
def update_recipient(recipient_id):
    recipient, data = owned_recipient(recipient_id), v.body()
    checks = {"name": lambda d: v.text(d, "name", "Name"), "phone": v.phone, "language": v.language, "timezone": v.timezone}
    updates = {key: check(data) for key, check in checks.items() if key in data}
    if not updates:
        raise v.ApiError("Nothing to update")
    db = get_db()
    # Settle the medications first, so a changed timezone can't ring for an hour that just "passed"
    new_language = updates.get("language", recipient["language"])
    for p in db.prescriptions.find({"recipient_id": recipient["_id"]}):
        changes = {}
        if updates.get("timezone", recipient["timezone"]) != recipient["timezone"]:
            changes["active_since"] = clock.now()
        if new_language != recipient["language"]:
            # A hand-written translation belongs to the old language
            changes.update(instructions_translated="", dosage_translated="")
            changes["message"] = messages.build({**p, **changes}, new_language)
        if changes:
            db.prescriptions.update_one({"_id": p["_id"]}, {"$set": changes})
    db.recipients.update_one({"_id": recipient["_id"]}, {"$set": updates})
    return jsonify(message="Saved")


@recipient_blueprint.delete("/<recipient_id>")
@require_auth
def delete_recipient(recipient_id):
    recipient, db = owned_recipient(recipient_id), get_db()
    db.prescriptions.delete_many({"recipient_id": recipient["_id"]})
    db.call_logs.delete_many({"recipient_id": recipient["_id"]})
    db.recipients.delete_one({"_id": recipient["_id"]})
    return jsonify(message="Deleted")
