import certifi
from pymongo import ASCENDING, DESCENDING, MongoClient

import config

_client: MongoClient | None = None


def get_db():
    global _client
    if _client is None:
        tls = {"tlsCAFile": certifi.where()} if config.MONGODB_URI.startswith("mongodb+srv") else {}
        # tz_aware: timestamps must reach the browser marked as UTC, or it shows the wrong hour
        _client = MongoClient(config.MONGODB_URI, tz_aware=True, serverSelectionTimeoutMS=4000,
                              connectTimeoutMS=4000, socketTimeoutMS=20000, **tls)
    return _client[config.DB_NAME]


def ensure_indexes() -> None:
    db = get_db()
    db.guardians.create_index("email", unique=True)
    db.recipients.create_index("guardian_id")
    db.prescriptions.create_index("recipient_id")
    db.prescriptions.create_index("status")
    db.call_logs.create_index([("recipient_id", ASCENDING), ("timestamp", DESCENDING)])
    db.call_logs.create_index([("guardian_id", ASCENDING), ("status", ASCENDING)])
    # One scheduled call per dose, enforced by the database. Test calls are exempt.
    db.call_logs.create_index(
        [("prescription_id", ASCENDING), ("date", ASCENDING), ("scheduled_time", ASCENDING)],
        unique=True,
        name="one_call_per_dose",
        partialFilterExpression={"kind": "scheduled"},
    )
