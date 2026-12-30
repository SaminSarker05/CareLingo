from flask import Blueprint, g, jsonify

import validation as v
from auth import require_auth
from db import get_db
from serialize import to_json

guardian_blueprint = Blueprint("guardians", __name__)


@guardian_blueprint.get("/me")
@require_auth
def get_profile():
    guardian = get_db().guardians.find_one({"_id": g.guardian_id}, {"password_hash": 0})
    if not guardian:
        raise v.ApiError("Please log in again", 401)
    return jsonify(to_json(guardian))


@guardian_blueprint.put("/me")
@require_auth
def update_profile():
    data = v.body()
    updates = {}
    if "name" in data:
        updates["name"] = v.text(data, "name", "Name")
    if "phone" in data:
        updates["phone"] = v.phone(data)
    if not updates:
        raise v.ApiError("Nothing to update")
    get_db().guardians.update_one({"_id": g.guardian_id}, {"$set": updates})
    return jsonify(message="Saved")
