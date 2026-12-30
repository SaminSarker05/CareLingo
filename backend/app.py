import hmac
import logging
import os
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from pymongo.errors import DuplicateKeyError, PyMongoError
from werkzeug.exceptions import HTTPException, NotFound
from werkzeug.security import check_password_hash, generate_password_hash

import config
import scheduler
import validation as v
from auth import create_token
from db import get_db
from rate_limits import limiter
from routes.call_logs import call_log_blueprint
from routes.guardians import guardian_blueprint
from routes.prescriptions import prescription_blueprint
from routes.recipients import recipient_blueprint

logging.basicConfig(level=logging.INFO)
logging.getLogger("apscheduler.executors.default").setLevel(logging.WARNING)
log = logging.getLogger(__name__)

WEBSITE = Path(__file__).parent.parent / "frontend" / "dist"
_NO_ACCOUNT_HASH = generate_password_hash("compared against when the email is unknown, so both take equally long")

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
limiter.init_app(app)
app.register_blueprint(guardian_blueprint, url_prefix="/api/guardians")
app.register_blueprint(recipient_blueprint, url_prefix="/api/recipients")
app.register_blueprint(prescription_blueprint, url_prefix="/api/prescriptions")
app.register_blueprint(call_log_blueprint, url_prefix="/api/calls")


@app.after_request
def security_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; font-src 'self' data:; object-src 'none'; "
        "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if config.PRODUCTION:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(v.ApiError)
def api_error(exc):
    return jsonify(message=exc.message), exc.code


@app.errorhandler(429)
def too_many(_exc):
    return jsonify(message="Too many attempts. Please wait a few minutes and try again."), 429


@app.errorhandler(HTTPException)
def http_error(exc):
    return jsonify(message=exc.description), exc.code


@app.errorhandler(PyMongoError)
def db_error(exc):
    log.error("Database error: %s", type(exc).__name__)
    return jsonify(message="The database is not responding. Please try again."), 503


@app.get("/api/live")
def live():
    """For the host: should this process be restarted? A database outage is not a reason to."""
    return jsonify(ok=not scheduler.is_stuck()), 503 if scheduler.is_stuck() else 200


@app.get("/api/health")
def health():
    """For monitoring: are reminders going out right now?"""
    get_db().command("ping")
    return jsonify(ok=scheduler.is_healthy(), **scheduler.describe()), 200 if scheduler.is_healthy() else 503


@app.get("/api/settings")
def settings():
    return jsonify(calls=config.CALL_PROVIDER, invite_only=bool(config.SIGNUP_CODE))


@app.post("/api/register")
@limiter.limit("5/minute;20/hour")
def register():
    data = v.body()
    if config.SIGNUP_CODE:
        code = v.text(data, "code", "Invite code")
        if not hmac.compare_digest(code.encode(), config.SIGNUP_CODE.encode()):
            raise v.ApiError("That invite code isn't right", 403)
    guardian = {
        "name": v.text(data, "name", "Name"),
        "email": v.email(data),
        "phone": v.phone(data),
        "password_hash": generate_password_hash(v.password(data)),
    }
    try:
        guardian_id = get_db().guardians.insert_one(guardian).inserted_id
    except DuplicateKeyError:
        raise v.ApiError("An account with this email already exists", 409) from None
    return jsonify(token=create_token(str(guardian_id)), name=guardian["name"]), 201


@app.post("/api/login")
@limiter.limit("10/minute;50/hour")
def login():
    data = v.body()
    email, password = data.get("email"), data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        raise v.ApiError("Email and password are required")
    guardian = get_db().guardians.find_one({"email": email.strip().lower()})
    if not check_password_hash(guardian["password_hash"] if guardian else _NO_ACCOUNT_HASH, password) or not guardian:
        raise v.ApiError("That email and password don't match", 401)
    return jsonify(token=create_token(str(guardian["_id"])), name=guardian["name"])


@app.get("/")
@app.get("/<path:path>")
def website(path=""):
    """The built frontend. Page addresses like /people/123 are handled in the browser."""
    if path.startswith("api/"):
        raise NotFound()
    if path and (WEBSITE / path).is_file():
        # Files in assets/ have a fingerprint in their name, so they can be cached for good
        return send_from_directory(WEBSITE, path, max_age=31536000 if path.startswith("assets/") else 3600)
    if path.startswith("assets/") or not (WEBSITE / "index.html").is_file():
        raise NotFound()
    return send_from_directory(WEBSITE, "index.html", max_age=0)


if __name__ == "__main__":
    # Local development. Servers use wsgi.py.
    # In debug mode Flask runs two processes; only the serving one may place calls
    if not config.DEBUG or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        scheduler.start_when_database_is_ready()
    app.run(host="127.0.0.1", port=config.PORT, debug=config.DEBUG)
