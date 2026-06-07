from flask import Blueprint, jsonify, request
from bson import ObjectId
from bson.errors import InvalidId

from db import get_db
from auth import require_auth

call_log_blueprint = Blueprint("call_logs", __name__)


def _serialize(doc: dict) -> dict:
    doc["_id"] = str(doc["_id"])
    doc["recipient_id"] = str(doc.get("recipient_id", ""))
    doc["prescription_id"] = str(doc.get("prescription_id", ""))
    if "timestamp" in doc:
        doc["timestamp"] = doc["timestamp"].isoformat()
    return doc


@call_log_blueprint.route("/recipient/<recipient_id>", methods=["GET"])
@require_auth
def get_call_logs(recipient_id: str):
    try:
        r_oid = ObjectId(recipient_id)
    except InvalidId:
        return jsonify({"message": "Invalid ID"}), 400

    db = get_db()
    recipient = db.recipients.find_one({"_id": r_oid, "guardian_id": ObjectId(request.guardian_id)})
    if not recipient:
        return jsonify({"message": "Recipient not found"}), 404

    logs = list(db.call_logs.find({"recipient_id": r_oid}).sort("timestamp", -1).limit(50))
    return jsonify([_serialize(log) for log in logs]), 200
