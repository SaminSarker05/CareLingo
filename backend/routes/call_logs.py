from datetime import timedelta

from flask import Blueprint, Response, g, jsonify
from pymongo import ReturnDocument

import clock
import config
import validation as v
from auth import read_call_token, require_auth
from calls.twilio_provider import twiml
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


@call_log_blueprint.post("/next")
@require_auth
def next_call():
    """The call ringing in this guardian's browser, or null.

    Calls ring one at a time. A waiting call only starts its ring time when it is
    first shown here, so doses due together don't expire behind each other.
    """
    db, now = get_db(), clock.now()
    mine = {"guardian_id": g.guardian_id}
    call = db.call_logs.find_one(
        {**mine, "status": "ringing", "shown_at": {"$gte": now - timedelta(seconds=config.RING_SECONDS)}}
    ) or db.call_logs.find_one_and_update(
        {**mine, "status": "waiting", "timestamp": {"$gte": now - timedelta(minutes=config.WAIT_MINUTES)}},
        {"$set": {"status": "ringing", "shown_at": now}},
        sort=[("timestamp", 1), ("_id", 1)],
        return_document=ReturnDocument.AFTER,
    )
    recipient = call and db.recipients.find_one({"_id": call["recipient_id"]})
    if not recipient:
        return jsonify(None)
    return jsonify(to_json({**call, "recipient": {k: recipient[k] for k in ("_id", "name", "phone", "language", "color")}}))


@call_log_blueprint.route("/words/<token>", methods=["GET", "POST"])
def words(token):
    """Twilio fetches what to say from here when the patient picks up."""
    call_id = read_call_token(token)
    call = call_id and get_db().call_logs.find_one({"_id": call_id})
    if not call:
        raise v.ApiError("Not found", 404)
    return Response(twiml(call["message"]["segments"]), mimetype="text/xml")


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
