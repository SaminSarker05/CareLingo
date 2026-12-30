import os
import sys
from pathlib import Path

os.environ.update(SECRET_KEY="t" * 40, DB_NAME="carelingo_test", CALL_PROVIDER="simulated", SIGNUP_CODE="", APP_ENV="test",
                  MONGODB_URI=os.getenv("TEST_MONGODB_URI", "mongodb://127.0.0.1:27018"))
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

import clock
import messages
from app import app
from db import ensure_indexes, get_db
from rate_limits import limiter

limiter.enabled = False  # test_production.py switches it on


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Tests never reach the real translation service."""
    monkeypatch.setattr(messages, "translate", lambda value, language: f"<{language}:{value}>")


@pytest.fixture
def at(monkeypatch):
    """at(moment) sets the time everywhere in the backend."""
    return lambda moment: monkeypatch.setattr(clock, "now", lambda: moment)


@pytest.fixture
def db():
    database = get_db()
    assert database.name == "carelingo_test"
    for name in ("guardians", "recipients", "prescriptions", "call_logs"):
        database[name].delete_many({})
    ensure_indexes()
    return database


class Client:
    def __init__(self, email):
        self.http = app.test_client()
        self.headers = {}
        res = self.post("/register", name="Sam", email=email, password="password1", phone="+12125551234")
        self.headers = {"Authorization": f"Bearer {res.json['token']}"}

    def _send(self, method, path, body=None):
        return getattr(self.http, method)("/api" + path, json=body, headers=self.headers)

    def get(self, path): return self._send("get", path)
    def post(self, path, **body): return self._send("post", path, body)
    def put(self, path, **body): return self._send("put", path, body)
    def delete(self, path): return self._send("delete", path)

    def person(self, **over):
        body = {"name": "Asha", "phone": "+1 (212) 555-0101", "language": "hi-IN", "timezone": "America/New_York", **over}
        return self.post("/recipients", **body).json["_id"]

    def med(self, person, **over):
        body = {"recipient_id": person, "medication": "Metformin", "dosage": "500 mg", "instructions": "",
                "schedule": [{"day": "Monday", "time": "08:00"}], **over}
        return self.post("/prescriptions", **body)


@pytest.fixture
def sam(db): return Client("sam@example.com")


@pytest.fixture
def eve(db): return Client("eve@example.com")
