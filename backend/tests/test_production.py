import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import app as app_module
import scheduler
from app import app
from rate_limits import limiter

SIGNUP = {"name": "S", "email": "s@example.com", "password": "password1", "phone": "+12125551234"}


@pytest.fixture
def http(db):
    return app.test_client()


def test_invite_code(http, monkeypatch):
    assert http.get("/api/settings").json == {"calls": "simulated", "invite_only": False}
    monkeypatch.setattr("config.SIGNUP_CODE", "family-2026")
    assert http.get("/api/settings").json["invite_only"] is True
    assert http.post("/api/register", json=SIGNUP).status_code == 400
    assert http.post("/api/register", json={**SIGNUP, "code": "wrong-é"}).status_code == 403
    assert http.post("/api/register", json={**SIGNUP, "code": "family-2026"}).status_code == 201


def test_rate_limit_is_per_visitor(http, monkeypatch):
    monkeypatch.setattr("config.PRODUCTION", True)
    monkeypatch.setattr(limiter, "enabled", True)
    limiter.reset()

    def attempt(address, forged="1.1.1.1"):
        headers = {"CF-Connecting-IP": address, "X-Forwarded-For": forged}
        return http.post("/api/login", json={"email": "a@b.co", "password": "x"}, headers=headers).status_code
    codes = [attempt("9.9.9.9", forged=f"1.1.1.{i}") for i in range(11)]
    assert codes == [401] * 10 + [429]
    assert attempt("8.8.8.8") == 401
    limiter.reset()


def test_huge_request_is_refused(http):
    assert http.post("/api/login", data="x" * 70_000, content_type="application/json").status_code == 413


def test_website_and_headers(http, monkeypatch, tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<title>home</title>")
    (tmp_path / "assets" / "app-1.js").write_text("js")
    (tmp_path.parent / "secret.txt").write_text("secret")
    monkeypatch.setattr(app_module, "WEBSITE", tmp_path)
    for path in ("/", "/people/123"):
        page = http.get(path)
        assert b"home" in page.data and "default-src 'self'" in page.headers["Content-Security-Policy"]
    assert "31536000" in http.get("/assets/app-1.js").headers["Cache-Control"]
    assert http.get("/assets/old.js").status_code == 404
    for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt"):
        assert b"secret" not in http.get(path).data
    missing = http.get("/api/nothing")
    assert missing.status_code == 404 and missing.is_json


def test_health(http, monkeypatch, at):
    now = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)
    at(now)
    codes = lambda: (http.get("/api/live").status_code, http.get("/api/health").status_code)
    monkeypatch.setattr(scheduler, "started", False)
    monkeypatch.setattr(scheduler, "waiting_for", "database, OperationFailure 13")
    assert http.get("/api/health").json["scheduler"] == "waiting: database, OperationFailure 13"
    assert codes() == (200, 503)  # still waiting for the database: alive, but not sending reminders
    monkeypatch.setattr(scheduler, "started", True)
    monkeypatch.setattr(scheduler, "last_check", now - timedelta(seconds=30))
    assert codes() == (200, 200)
    monkeypatch.setattr(scheduler, "last_check", now - timedelta(minutes=3))
    assert codes() == (503, 503)


@pytest.mark.parametrize("change, error", [
    ({}, None), ({"DEBUG": "true"}, "DEBUG"), ({"MONGODB_URI": " "}, "MONGODB_URI"),
    ({"SIGNUP_CODE": "short"}, "SIGNUP_CODE"), ({"SECRET_KEY": "short"}, "SECRET_KEY"),
])
def test_production_refuses_unsafe_settings(change, error):
    env = {**os.environ, "APP_ENV": "production", "DEBUG": "false", "SECRET_KEY": "k" * 40,
           "MONGODB_URI": "mongodb://example.invalid", "SIGNUP_CODE": "family-2026", **change}
    run = subprocess.run([sys.executable, "-c", "import config"], cwd=Path(__file__).parent.parent,
                         env=env, capture_output=True, text=True)
    assert (run.returncode == 0) if error is None else (error in run.stderr)
