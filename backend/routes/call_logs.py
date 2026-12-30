from datetime import datetime, timedelta, timezone

from flask import Blueprint, g, jsonify

import config
import validation as v
from auth import require_auth
from db import get_db
from routes.recipients import owned_recipient
from serialize import to_json

call_log_blueprint = Blueprint("call_logs", __name__)


@call_log_blueprint.get("/recipient/<recipient_id>")
@require_auth
def list_calls(recipient_id):
    recipient = owned_recipient(recipient_id)
    return jsonify(to_json(list(
        get_db().call_logs.find({"recipient_id": recipient["_id"]}).sort("timestamp", -1).limit(50)
    )))


@call_log_blueprint.get("/ringing")
@require_auth
def ringing():
    """The oldest call still ringing in this guardian's browser, or null."""
    db = get_db()
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=config.RING_SECONDS)
    call = db.call_logs.find_one(
        {"guardian_id": g.guardian_id, "status": "ringing", "timestamp": {"$gte": cutoff}}, sort=[("timestamp", 1)]
    )
    if not call:
        return jsonify(None)
    recipient = db.recipients.find_one({"_id": call["recipient_id"]})
    if not recipient:
        return jsonify(None)
    return jsonify(to_json({**call, "recipient": {k: recipient[k] for k in ("_id", "name", "phone", "language", "color")}}))


@call_log_blueprint.post("/<call_id>/<action>")
@require_auth
def respond(call_id, action):
    status = {"answer": "answered", "decline": "missed"}.get(action)
    if not status:
        raise v.ApiError("Not found", 404)
    result = get_db().call_logs.update_one(
        {"_id": v.oid(call_id), "guardian_id": g.guardian_id, "status": "ringing"}, {"$set": {"status": status}}
    )
    if not result.matched_count:
        raise v.ApiError("This call has already ended", 409)
    return jsonify(status=status)
