from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from flask import Blueprint, jsonify

import messages
import validation as v
from auth import require_auth
from db import get_db
from routes.recipients import owned_recipient
from scheduler import call_recipient
from serialize import to_json

prescription_blueprint = Blueprint("prescriptions", __name__)

_WORDS = {
    "medication": lambda d: v.text(d, "medication", "Medication"),
    "dosage": lambda d: v.text(d, "dosage", "Dose"),
    "instructions": lambda d: v.text(d, "instructions", "Note", 300, required=False),
    "dosage_translated": lambda d: v.text(d, "dosage_translated", "Translation", 300, required=False),
    "instructions_translated": lambda d: v.text(d, "instructions_translated", "Translation", 600, required=False),
}


def _owned(prescription_id) -> tuple[dict, dict]:
    prescription = get_db().prescriptions.find_one({"_id": v.oid(prescription_id)})
    if not prescription:
        raise v.ApiError("Medication not found", 404)
    return prescription, owned_recipient(prescription["recipient_id"])


@prescription_blueprint.post("")
@require_auth
def create_prescription():
    data = v.body()
    recipient = owned_recipient(data.get("recipient_id"))
    doc = {key: check(data) for key, check in _WORDS.items()}
    doc.update(
        recipient_id=recipient["_id"],
        schedule=v.schedule(data),
        status="active",
        active_since=datetime.now(timezone.utc),
    )
    doc["message"] = messages.build(doc, recipient["language"])
    get_db().prescriptions.insert_one(doc)
    return jsonify(to_json(doc)), 201


@prescription_blueprint.put("/<prescription_id>")
@require_auth
def update_prescription(prescription_id):
    prescription, recipient = _owned(prescription_id)
    data = v.body()
    updates = {key: check(data) for key, check in _WORDS.items() if key in data}
    # New English wording makes an old hand-written translation wrong
    for key in ("dosage", "instructions"):
        if key in updates and updates[key] != prescription[key] and f"{key}_translated" not in data:
            updates[f"{key}_translated"] = ""
    if "schedule" in data:
        updates["schedule"] = v.schedule(data)
    if "status" in data:
        updates["status"] = v.status(data)
    if not updates:
        raise v.ApiError("Nothing to update")

    rescheduled = "schedule" in updates and updates["schedule"] != prescription["schedule"]
    resumed = updates.get("status") == "active" and prescription["status"] != "active"
    if rescheduled or resumed:
        updates["active_since"] = datetime.now(timezone.utc)
    if any(updates.get(k, prescription.get(k)) != prescription.get(k) for k in _WORDS):
        updates["message"] = messages.build({**prescription, **updates}, recipient["language"])
    get_db().prescriptions.update_one({"_id": prescription["_id"]}, {"$set": updates})
    return jsonify(to_json({**prescription, **updates}))


@prescription_blueprint.delete("/<prescription_id>")
@require_auth
def delete_prescription(prescription_id):
    prescription, _ = _owned(prescription_id)
    get_db().prescriptions.delete_one({"_id": prescription["_id"]})
    return jsonify(message="Deleted")


@prescription_blueprint.post("/<prescription_id>/call")
@require_auth
def call_now(prescription_id):
    prescription, recipient = _owned(prescription_id)
    now = datetime.now(timezone.utc)
    local = now.astimezone(ZoneInfo(recipient["timezone"]))
    entry = call_recipient(recipient, prescription, "test", local.date().isoformat(), local.strftime("%H:%M"), now)
    if entry["status"] == "failed":
        raise v.ApiError("The call could not be placed", 502)
    return jsonify(to_json(entry)), 201
