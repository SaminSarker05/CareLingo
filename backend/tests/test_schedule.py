from datetime import datetime, timedelta, timezone

import schedule

UTC = timezone.utc
OLD = datetime(2020, 1, 1, tzinfo=UTC)


def med(day, time, since=OLD, status="active"):
    return {"schedule": [{"day": day, "time": time}], "active_since": since, "status": status, "medication": "X"}


def due(p, tz, *when):
    return [(d.isoformat(), t) for d, t in schedule.due(p, tz, datetime(*when, tzinfo=UTC), 10)]


def test_uses_patient_timezone_in_winter_and_summer():
    p = med("Monday", "08:00")
    assert due(p, "America/New_York", 2026, 1, 5, 13, 0) == [("2026-01-05", "08:00")]
    assert due(p, "America/New_York", 2026, 7, 6, 12, 0) == [("2026-07-06", "08:00")]
    assert due(p, "America/New_York", 2026, 1, 5, 8, 0) == []


def test_day_is_the_patients_day():
    # Monday 08:00 in Tokyo is still Sunday in UTC
    assert due(med("Monday", "08:00"), "Asia/Tokyo", 2026, 1, 4, 23, 0) == [("2026-01-05", "08:00")]


def test_never_early_and_only_ten_minutes_late():
    p = med("Monday", "08:00")
    assert due(p, "UTC", 2026, 1, 5, 7, 59, 59) == []
    assert due(p, "UTC", 2026, 1, 5, 8, 9, 59) != []
    assert due(p, "UTC", 2026, 1, 5, 8, 10) == []


def test_late_start_across_midnight():
    assert due(med("Monday", "23:58"), "UTC", 2026, 1, 6, 0, 3) == [("2026-01-05", "23:58")]


def test_daylight_saving_gap_rings_once():
    # 02:30 does not exist in New York on 8 March 2026; it rings at 03:30 local time
    p, start = med("Sunday", "02:30"), datetime(2026, 3, 8, 5, 0, tzinfo=UTC)
    hits = [m for m in range(0, 300, 10) if schedule.due(p, "America/New_York", start + timedelta(minutes=m), 10)]
    assert hits == [150]


def test_daylight_saving_repeat_rings_once():
    p, start = med("Sunday", "01:30"), datetime(2026, 11, 1, 4, 0, tzinfo=UTC)
    hits = [m for m in range(0, 300, 10) if schedule.due(p, "America/New_York", start + timedelta(minutes=m), 10)]
    assert len(hits) == 1


def test_new_medication_does_not_ring_for_an_earlier_dose():
    p = med("Monday", "08:00", since=datetime(2026, 1, 5, 8, 5, tzinfo=UTC))
    assert due(p, "UTC", 2026, 1, 5, 8, 6) == []


def test_next_dose_wraps_to_next_week_and_skips_paused():
    now = datetime(2026, 1, 5, 9, 0, tzinfo=UTC)
    assert schedule.next_dose([med("Monday", "08:00")], "UTC", now)["in_days"] == 7
    assert schedule.next_dose([med("Monday", "10:00", status="paused")], "UTC", now) is None


def week_of(slots, calls, now):
    p = {**med("Monday", "08:00"), "_id": 1, "schedule": [{"day": d, "time": t} for d, t in slots]}
    rows = [{"kind": k, "prescription_id": 1, "date": d, "scheduled_time": t, "status": s} for k, d, t, s in calls]
    return [d["state"] for d in schedule.week([p], rows, "UTC", now, 10)]


def test_week_states():
    slots = [(d, "08:00") for d in ("Monday", "Tuesday", "Wednesday", "Friday")]
    calls = [("scheduled", "2026-01-05", "08:00", "answered"), ("scheduled", "2026-01-06", "08:00", "missed"),
             ("test", "2026-01-08", "08:00", "answered")]
    states = week_of(slots, calls, datetime(2026, 1, 7, 12, 0, tzinfo=UTC))  # Wednesday noon
    assert states == ["answered", "missed", "norecord", "empty", "upcoming", "empty", "empty"]


def test_week_does_not_tick_a_day_with_an_uncalled_dose():
    slots, answered = [("Monday", "08:00"), ("Monday", "20:00")], [("scheduled", "2026-01-05", "08:00", "answered")]
    assert week_of(slots, answered, datetime(2026, 1, 5, 12, 0, tzinfo=UTC))[0] == "upcoming"
    assert week_of(slots, answered, datetime(2026, 1, 5, 20, 5, tzinfo=UTC))[0] == "upcoming"  # may still ring late
    assert week_of(slots, answered, datetime(2026, 1, 5, 23, 0, tzinfo=UTC))[0] == "norecord"
    both = answered + [("scheduled", "2026-01-05", "20:00", "answered")]
    assert week_of(slots, both, datetime(2026, 1, 5, 23, 0, tzinfo=UTC))[0] == "answered"
