import os
import logging

from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

from db import get_db
from auth import create_token
from routes.guardians import guardian_blueprint
from routes.recipients import recipient_blueprint
from routes.prescriptions import prescription_blueprint
from routes.call_logs import call_log_blueprint

load_dotenv()
logging.basicConfig(level=logging.INFO)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-me-in-production")
CORS(app)

app.register_blueprint(guardian_blueprint, url_prefix="/guardians")
app.register_blueprint(recipient_blueprint, url_prefix="/recipients")
app.register_blueprint(prescription_blueprint, url_prefix="/prescriptions")
app.register_blueprint(call_log_blueprint, url_prefix="/call-logs")


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    phone = data.get("phone", "").strip()

    if not all([name, email, password, phone]):
        return jsonify({"message": "All fields are required"}), 400

    db = get_db()
    if db.guardians.find_one({"email": email}):
        return jsonify({"message": "Email already registered"}), 409

    result = db.guardians.insert_one({
        "name": name,
        "email": email,
        "password_hash": generate_password_hash(password),
        "phone": phone,
        "recipients": [],
    })
    token = create_token(str(result.inserted_id), email)
    return jsonify({"token": token, "name": name}), 201


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"message": "Email and password are required"}), 400

    db = get_db()
    guardian = db.guardians.find_one({"email": email})
    if not guardian or not check_password_hash(guardian["password_hash"], password):
        return jsonify({"message": "Invalid email or password"}), 401

    token = create_token(str(guardian["_id"]), email)
    return jsonify({"token": token, "name": guardian["name"]}), 200


if __name__ == "__main__":
    # Only start the scheduler in the Werkzeug child process, not the reloader watcher
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        from scheduler import start_scheduler
        start_scheduler()
    app.run(debug=True)
