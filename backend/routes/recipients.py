from flask import Blueprint, jsonify, request
from bson import ObjectId
from bson.errors import InvalidId

from db import get_db
from auth import require_auth

recipient_blueprint = Blueprint("recipients", __name__)


def _serialize(doc: dict) -> dict:
    doc["_id"] = str(doc["_id"])
    doc["guardian_id"] = str(doc.get("guardian_id", ""))
    doc["prescriptions"] = [str(p) for p in doc.get("prescriptions", [])]
    doc["call_logs"] = [str(c) for c in doc.get("call_logs", [])]
    return doc


def _parse_oid(value: str) -> ObjectId | None:
    try:
        return ObjectId(value)
    except InvalidId:
        return None


@recipient_blueprint.route("", methods=["GET"])
@require_auth
def list_recipients():
    db = get_db()
    recipients = list(db.recipients.find({"guardian_id": ObjectId(request.guardian_id)}))
    return jsonify([_serialize(r) for r in recipients]), 200


@recipient_blueprint.route("/<recipient_id>", methods=["GET"])
@require_auth
def get_recipient(recipient_id: str):
    oid = _parse_oid(recipient_id)
    if not oid:
        return jsonify({"message": "Invalid ID"}), 400
    db = get_db()
    recipient = db.recipients.find_one({"_id": oid, "guardian_id": ObjectId(request.guardian_id)})
    if not recipient:
        return jsonify({"message": "Recipient not found"}), 404
    return jsonify(_serialize(recipient)), 200


@recipient_blueprint.route("", methods=["POST"])
@require_auth
def create_recipient():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    phone = data.get("phone", "").strip()
    language = data.get("language", "").strip()
    timezone = data.get("timezone", "UTC").strip()

    if not all([name, phone, language]):
        return jsonify({"message": "name, phone, and language are required"}), 400

    db = get_db()
    guardian_oid = ObjectId(request.guardian_id)
    doc = {
        "guardian_id": guardian_oid,
        "name": name,
        "phone": phone,
        "language": language,
        "timezone": timezone,
        "prescriptions": [],
        "call_logs": [],
    }
    result = db.recipients.insert_one(doc)
    db.guardians.update_one({"_id": guardian_oid}, {"$push": {"recipients": result.inserted_id}})
    return jsonify({"_id": str(result.inserted_id), "message": "Recipient created"}), 201


@recipient_blueprint.route("/<recipient_id>", methods=["PUT"])
@require_auth
def update_recipient(recipient_id: str):
    oid = _parse_oid(recipient_id)
    if not oid:
        return jsonify({"message": "Invalid ID"}), 400
    data = request.get_json() or {}
    updates = {k: v for k, v in data.items() if k in {"name", "phone", "language", "timezone"} and v}
    if not updates:
        return jsonify({"message": "No valid fields to update"}), 400
    result = get_db().recipients.update_one(
        {"_id": oid, "guardian_id": ObjectId(request.guardian_id)},
        {"$set": updates},
    )
    if result.matched_count == 0:
        return jsonify({"message": "Recipient not found"}), 404
    return jsonify({"message": "Recipient updated"}), 200


@recipient_blueprint.route("/<recipient_id>", methods=["DELETE"])
@require_auth
def delete_recipient(recipient_id: str):
    oid = _parse_oid(recipient_id)
    if not oid:
        return jsonify({"message": "Invalid ID"}), 400
    db = get_db()
    guardian_oid = ObjectId(request.guardian_id)
    result = db.recipients.delete_one({"_id": oid, "guardian_id": guardian_oid})
    if result.deleted_count == 0:
        return jsonify({"message": "Recipient not found"}), 404
    db.guardians.update_one({"_id": guardian_oid}, {"$pull": {"recipients": oid}})
    db.prescriptions.delete_many({"recipient_id": oid})
    db.call_logs.delete_many({"recipient_id": oid})
    return jsonify({"message": "Recipient deleted"}), 200
