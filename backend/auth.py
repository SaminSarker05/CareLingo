from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from bson import ObjectId
from flask import g, request

import config
from validation import ApiError


def create_token(guardian_id: str) -> str:
    payload = {"sub": guardian_id, "exp": datetime.now(timezone.utc) + timedelta(days=7)}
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
        return f(*args, **kwargs)
    return decorated
