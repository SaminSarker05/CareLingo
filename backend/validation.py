import re
from datetime import datetime
from zoneinfo import ZoneInfo

from bson import ObjectId
from flask import request

from messages import PHRASES, valid_dose

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
STATUSES = {"active", "paused", "done"}


class ApiError(Exception):
    def __init__(self, message: str, code: int = 400):
        super().__init__(message)
        self.message, self.code = message, code


def body() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("Expected a JSON object")
    return data


def oid(value) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise ApiError("Invalid ID")
    return ObjectId(value)


def text(data: dict, key: str, label: str, limit: int = 100, required: bool = True) -> str:
    value = data.get(key, "")
    if not isinstance(value, str):
        raise ApiError(f"{label} must be text")
    value = " ".join(value.split())
    if required and not value:
        raise ApiError(f"{label} is required")
    if len(value) > limit:
        raise ApiError(f"{label} must be {limit} characters or fewer")
    return value


def email(data: dict) -> str:
    value = text(data, "email", "Email", 254).lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        raise ApiError("Enter a valid email address")
    return value


def password(data: dict) -> str:
    value = data.get("password")
    if not isinstance(value, str) or not 8 <= len(value) <= 200:
        raise ApiError("Password must be at least 8 characters")
    return value


def phone(data: dict) -> str:
    value = re.sub(r"[\s().-]", "", text(data, "phone", "Phone number", 40))
    if not re.fullmatch(r"\+[1-9]\d{7,14}", value):
        raise ApiError("Enter the phone number with its country code, like +1 212 555 1234")
    return value


def language(data: dict) -> str:
    value = data.get("language")
    if not isinstance(value, str) or value not in PHRASES:
        raise ApiError("Choose a supported language")
    return value


def timezone(data: dict) -> str:
    value = text(data, "timezone", "Timezone")
    try:
        ZoneInfo(value)
    except Exception:
        raise ApiError("Choose a valid timezone") from None
    return value


def schedule(data: dict) -> list[dict]:
    value = data.get("schedule")
    if not isinstance(value, list) or not value:
        raise ApiError("Choose at least one day and time")
    slots = set()
    for entry in value:
        if not isinstance(entry, dict) or entry.get("day") not in DAYS:
            raise ApiError("Choose a valid day")
        time = entry.get("time")
        if not isinstance(time, str) or not re.fullmatch(r"\d\d:\d\d", time):
            raise ApiError("Times must look like 08:30")
        try:
            datetime.strptime(time, "%H:%M")
        except ValueError:
            raise ApiError("Times must look like 08:30") from None
        slots.add((DAYS.index(entry["day"]), time))
    if len(slots) > 84:
        raise ApiError("That is too many reminder times")
    return [{"day": DAYS[d], "time": t} for d, t in sorted(slots)]


def dosage(data: dict) -> str:
    value = text(data, "dosage", "Dose")
    if not valid_dose(value):
        raise ApiError("Enter a dose, like 500 mg or 1 tablet")
    return value


def status(data: dict) -> str:
    value = data.get("status")
    if not isinstance(value, str) or value not in STATUSES:
        raise ApiError("Status must be active, paused, or done")
    return value
