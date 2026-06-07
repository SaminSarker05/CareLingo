import os
import jwt
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import request, jsonify

_SECRET = os.getenv("SECRET_KEY", "change-me-in-production")


def create_token(guardian_id: str, email: str) -> str:
    payload = {
        "sub": guardian_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
    }
    return jwt.encode(payload, _SECRET, algorithm="HS256")


def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"message": "Authentication required"}), 401
        try:
            payload = jwt.decode(header[7:], _SECRET, algorithms=["HS256"])
            request.guardian_id = payload["sub"]
            request.guardian_email = payload["email"]
        except jwt.ExpiredSignatureError:
            return jsonify({"message": "Session expired, please log in again"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"message": "Invalid token"}), 401
        return f(*args, **kwargs)
    return decorated
