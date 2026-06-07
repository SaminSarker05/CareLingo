from flask import Blueprint, jsonify, request
from bson import ObjectId
from bson.errors import InvalidId

from db import get_db
from auth import require_auth

prescription_blueprint = Blueprint("prescriptions", __name__)

_VALID_DAYS = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}
_VALID_STATUSES = {"active", "paused", "done"}


def _serialize(doc: dict) -> dict:
    doc["_id"] = str(doc["_id"])
    if "recipient_id" in doc:
        doc["recipient_id"] = str(doc["recipient_id"])
    return doc


def _parse_oid(value: str) -> ObjectId | None:
    try:
        return ObjectId(value)
    except InvalidId:
        return None


def _guardian_owns_recipient(db, recipient_id: ObjectId, guardian_id: ObjectId) -> bool:
    return db.recipients.find_one({"_id": recipient_id, "guardian_id": guardian_id}) is not None


@prescription_blueprint.route("/recipient/<recipient_id>", methods=["GET"])
@require_auth
def list_for_recipient(recipient_id: str):
    r_oid = _parse_oid(recipient_id)
    if not r_oid:
        return jsonify({"message": "Invalid ID"}), 400
    db = get_db()
    if not _guardian_owns_recipient(db, r_oid, ObjectId(request.guardian_id)):
        return jsonify({"message": "Not authorized"}), 403
    prescriptions = list(db.prescriptions.find({"recipient_id": r_oid}))
    return jsonify([_serialize(p) for p in prescriptions]), 200


@prescription_blueprint.route("/<prescription_id>", methods=["GET"])
@require_auth
def get_prescription(prescription_id: str):
    oid = _parse_oid(prescription_id)
    if not oid:
        return jsonify({"message": "Invalid ID"}), 400
    db = get_db()
    prescription = db.prescriptions.find_one({"_id": oid})
    if not prescription:
        return jsonify({"message": "Prescription not found"}), 404
    if not _guardian_owns_recipient(db, prescription["recipient_id"], ObjectId(request.guardian_id)):
        return jsonify({"message": "Not authorized"}), 403
    return jsonify(_serialize(prescription)), 200


@prescription_blueprint.route("", methods=["POST"])
@require_auth
def create_prescription():
    data = request.get_json() or {}
    recipient_id = data.get("recipient_id", "")
    medication = data.get("medication", "").strip()
    dosage = data.get("dosage", "").strip()
    instructions = data.get("instructions", "").strip()
    schedule = data.get("schedule", [])

    if not all([recipient_id, medication, dosage]):
        return jsonify({"message": "recipient_id, medication, and dosage are required"}), 400

    r_oid = _parse_oid(recipient_id)
    if not r_oid:
        return jsonify({"message": "Invalid recipient ID"}), 400

    for entry in schedule:
        if entry.get("day") not in _VALID_DAYS:
            return jsonify({"message": f"Invalid day: {entry.get('day')}"}), 400

    db = get_db()
    if not _guardian_owns_recipient(db, r_oid, ObjectId(request.guardian_id)):
        return jsonify({"message": "Recipient not found or not authorized"}), 403

    doc = {
        "recipient_id": r_oid,
        "medication": medication,
        "dosage": dosage,
        "instructions": instructions,
        "schedule": schedule,
        "status": "active",
    }
    result = db.prescriptions.insert_one(doc)
    db.recipients.update_one({"_id": r_oid}, {"$push": {"prescriptions": result.inserted_id}})
    return jsonify({"_id": str(result.inserted_id), "message": "Prescription created"}), 201


@prescription_blueprint.route("/<prescription_id>", methods=["PUT"])
@require_auth
def update_prescription(prescription_id: str):
    oid = _parse_oid(prescription_id)
    if not oid:
        return jsonify({"message": "Invalid ID"}), 400
    data = request.get_json() or {}
    allowed = {"medication", "dosage", "instructions", "schedule", "status"}
    updates = {k: v for k, v in data.items() if k in allowed}
    if "status" in updates and updates["status"] not in _VALID_STATUSES:
        return jsonify({"message": "status must be active, paused, or done"}), 400
    if not updates:
        return jsonify({"message": "No valid fields to update"}), 400
    db = get_db()
    prescription = db.prescriptions.find_one({"_id": oid})
    if not prescription:
        return jsonify({"message": "Prescription not found"}), 404
    if not _guardian_owns_recipient(db, prescription["recipient_id"], ObjectId(request.guardian_id)):
        return jsonify({"message": "Not authorized"}), 403
    db.prescriptions.update_one({"_id": oid}, {"$set": updates})
    return jsonify({"message": "Prescription updated"}), 200


@prescription_blueprint.route("/<prescription_id>", methods=["DELETE"])
@require_auth
def delete_prescription(prescription_id: str):
    oid = _parse_oid(prescription_id)
    if not oid:
        return jsonify({"message": "Invalid ID"}), 400
    db = get_db()
    prescription = db.prescriptions.find_one({"_id": oid})
    if not prescription:
        return jsonify({"message": "Prescription not found"}), 404
    if not _guardian_owns_recipient(db, prescription["recipient_id"], ObjectId(request.guardian_id)):
        return jsonify({"message": "Not authorized"}), 403
    db.prescriptions.delete_one({"_id": oid})
    db.recipients.update_one(
        {"_id": prescription["recipient_id"]},
        {"$pull": {"prescriptions": oid}},
    )
    return jsonify({"message": "Prescription deleted"}), 200
