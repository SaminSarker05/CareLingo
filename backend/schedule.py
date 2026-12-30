"""Pure time logic. Schedules are weekly and always in the patient's own timezone."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

UTC = timezone.utc


def _slots(prescription: dict, on: date, tz: ZoneInfo) -> list[tuple[str, datetime]]:
    """(HH:MM, UTC instant) for each dose on a local calendar date."""
    since = prescription["active_since"].replace(second=0, microsecond=0)
    found = []
    for entry in prescription["schedule"]:
        if entry["day"] != on.strftime("%A"):
            continue
        at = datetime.combine(on, time.fromisoformat(entry["time"]), tzinfo=tz).astimezone(UTC)
        # A dose from before the medication was added or resumed was never due
        if at >= since:
            found.append((entry["time"], at))
    return found


def due(prescription: dict, tz_name: str, now: datetime, grace_minutes: int) -> list[tuple[date, str]]:
    """Doses that should ring now: never early, at most grace_minutes late."""
    tz = ZoneInfo(tz_name)
    today = now.astimezone(tz).date()
    grace = timedelta(minutes=grace_minutes)
    return [
        (day, hhmm)
        for day in (today - timedelta(days=1), today)  # yesterday covers doses just before midnight
        for hhmm, at in _slots(prescription, day, tz)
        if timedelta(0) <= now - at < grace
    ]


def next_dose(prescriptions: list[dict], tz_name: str, now: datetime) -> dict | None:
    tz = ZoneInfo(tz_name)
    today = now.astimezone(tz).date()
    upcoming = [
        (at, hhmm, p["medication"])
        for p in prescriptions if p["status"] == "active"
        for offset in range(8)
        for hhmm, at in _slots(p, today + timedelta(days=offset), tz) if at > now
    ]
    if not upcoming:
        return None
    at, hhmm, medication = min(upcoming)
    day = at.astimezone(tz).date()
    return {"at": at, "time": hhmm, "day": day.strftime("%A"), "in_days": (day - today).days, "medication": medication}


def week(prescriptions: list[dict], calls: list[dict], tz_name: str, now: datetime, grace_minutes: int) -> list[dict]:
    """Monday to Sunday: the state shown in each pill box compartment. Bad news outranks good."""
    tz = ZoneInfo(tz_name)
    today = now.astimezone(tz).date()
    monday = today - timedelta(days=today.weekday())
    scheduled = [c for c in calls if c["kind"] == "scheduled"]
    called = {(c["prescription_id"], c["date"], c["scheduled_time"]) for c in scheduled}
    result = []
    for offset in range(7):
        day = monday + timedelta(days=offset)
        statuses = {c["status"] for c in scheduled if c["date"] == day.isoformat()}
        uncalled = [
            at for p in prescriptions if p["status"] == "active"
            for hhmm, at in _slots(p, day, tz) if (p["_id"], day.isoformat(), hhmm) not in called
        ]
        if statuses & {"missed", "failed"}:
            state = "missed"
        elif any(now - at >= timedelta(minutes=grace_minutes) for at in uncalled):
            state = "norecord"
        elif uncalled or statuses & {"preparing", "placing", "waiting", "ringing"}:
            state = "upcoming"
        elif "answered" in statuses:
            state = "answered"
        else:
            state = "placed" if statuses else "empty"
        result.append({"day": day.strftime("%A"), "date": day.isoformat(), "state": state, "today": day == today})
    return result
