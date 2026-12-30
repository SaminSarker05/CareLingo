from datetime import timedelta
from functools import wraps

import jwt
from bson import ObjectId
from flask import g, request

import clock
import config
from db import get_db
from validation import ApiError


def create_token(guardian_id: str) -> str:
    payload = {"sub": guardian_id, "exp": clock.now() + timedelta(days=7)}
    return jwt.encode(payload, config.SECRET_KEY, algorithm="HS256")


def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            raise ApiError("Please log in", 401)
        try:
            payload = jwt.decode(header[7:], config.SECRET_KEY, algorithms=["HS256"])
            g.guardian_id = ObjectId(payload["sub"])
        except jwt.ExpiredSignatureError:
            raise ApiError("Your session expired. Please log in again.", 401) from None
        except Exception:
            raise ApiError("Please log in again", 401) from None
        if not get_db().guardians.find_one({"_id": g.guardian_id}, {"_id": 1}):
            raise ApiError("Please log in again", 401)
        return f(*args, **kwargs)
    return decorated
