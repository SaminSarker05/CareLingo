import logging
import os

from flask import Flask, jsonify
from pymongo.errors import DuplicateKeyError, PyMongoError
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

import config
import validation as v
from auth import create_token
from db import ensure_indexes, get_db
from routes.call_logs import call_log_blueprint
from routes.guardians import guardian_blueprint
from routes.prescriptions import prescription_blueprint
from routes.recipients import recipient_blueprint

logging.basicConfig(level=logging.INFO)
logging.getLogger("apscheduler.executors.default").setLevel(logging.WARNING)
log = logging.getLogger(__name__)

app = Flask(__name__)
app.register_blueprint(guardian_blueprint, url_prefix="/api/guardians")
app.register_blueprint(recipient_blueprint, url_prefix="/api/recipients")
app.register_blueprint(prescription_blueprint, url_prefix="/api/prescriptions")
app.register_blueprint(call_log_blueprint, url_prefix="/api/calls")


@app.errorhandler(v.ApiError)
def api_error(exc):
    return jsonify(message=exc.message), exc.code


@app.errorhandler(HTTPException)
def http_error(exc):
    return jsonify(message=exc.description), exc.code


@app.errorhandler(PyMongoError)
def db_error(exc):
    log.error("Database error: %s", exc)
    return jsonify(message="The database is not responding. Please try again."), 503


@app.get("/api/health")
def health():
    get_db().command("ping")
    return jsonify(ok=True, calls=config.CALL_PROVIDER)


@app.post("/api/register")
def register():
    data = v.body()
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
def login():
    data = v.body()
    email, password = data.get("email"), data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        raise v.ApiError("Email and password are required")
    guardian = get_db().guardians.find_one({"email": email.strip().lower()})
    if not guardian or not check_password_hash(guardian["password_hash"], password):
        raise v.ApiError("That email and password don't match", 401)
    return jsonify(token=create_token(str(guardian["_id"])), name=guardian["name"])


if __name__ == "__main__":
    # In debug mode Flask runs two processes; only the serving one may place calls
    if not config.DEBUG or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        from scheduler import start_scheduler
        ensure_indexes()
        start_scheduler()
    app.run(host="127.0.0.1", port=config.PORT, debug=config.DEBUG)
