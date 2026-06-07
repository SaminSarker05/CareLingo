from flask import Blueprint, jsonify, request
from bson import ObjectId

from db import get_db
from auth import require_auth

guardian_blueprint = Blueprint("guardians", __name__)


@guardian_blueprint.route("/me", methods=["GET"])
@require_auth
def get_profile():
    db = get_db()
    guardian = db.guardians.find_one({"_id": ObjectId(request.guardian_id)})
    if not guardian:
        return jsonify({"message": "Guardian not found"}), 404
    return jsonify({
        "_id": str(guardian["_id"]),
        "name": guardian["name"],
        "email": guardian["email"],
        "phone": guardian.get("phone", ""),
    }), 200


@guardian_blueprint.route("/me", methods=["PUT"])
@require_auth
def update_profile():
    data = request.get_json() or {}
    updates = {k: str(v).strip() for k, v in data.items() if k in {"name", "phone"} and v}
    if not updates:
        return jsonify({"message": "No valid fields to update"}), 400
    get_db().guardians.update_one({"_id": ObjectId(request.guardian_id)}, {"$set": updates})
    return jsonify({"message": "Profile updated"}), 200
