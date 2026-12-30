"""Creates (or resets) a demo account on the local database: demo@carelingo.test / carelingo-demo"""
from datetime import datetime, timedelta, timezone

from werkzeug.security import generate_password_hash

import config
import messages
from db import ensure_indexes, get_db
from validation import DAYS

EMAIL, PASSWORD = "demo@carelingo.test", "carelingo-demo"
PEOPLE = [
    ("Asha Verma", "+12125550101", "hi-IN", "America/New_York", [
        ("Metformin", "500 mg", "Take it with food.", DAYS, ["08:00", "20:00"]),
        ("Vitamin D", "1 tablet", "", ["Sunday"], ["09:00"])]),
    ("Chen Wei", "+12125550102", "cmn-CN", "America/Los_Angeles", [
        ("Amlodipine", "1 tablet", "Take it with a full glass of water.", DAYS, ["09:00"])]),
    ("Lucía Romero", "+12125550103", "es-ES", "America/Bogota", [
        ("Atorvastatin", "1 tablet", "Take it before going to bed.", ["Monday", "Wednesday", "Friday"], ["21:30"])]),
]


def main() -> None:
    if not config.MONGODB_URI.startswith(("mongodb://127.0.0.1", "mongodb://localhost")):
        raise SystemExit("Refusing to seed a database that isn't local")
    ensure_indexes()
    db = get_db()
    old = db.guardians.find_one({"email": EMAIL})
    if old:
        for r in db.recipients.find({"guardian_id": old["_id"]}):
            db.prescriptions.delete_many({"recipient_id": r["_id"]})
        db.call_logs.delete_many({"guardian_id": old["_id"]})
        db.recipients.delete_many({"guardian_id": old["_id"]})
        db.guardians.delete_one({"_id": old["_id"]})
    guardian = db.guardians.insert_one({
        "name": "Demo", "email": EMAIL, "phone": "+12125550100", "password_hash": generate_password_hash(PASSWORD),
    }).inserted_id
    for color, (name, phone, language, tz, meds) in enumerate(PEOPLE):
        rid = db.recipients.insert_one(
            {"guardian_id": guardian, "name": name, "phone": phone, "language": language, "timezone": tz, "color": color}).inserted_id
        for med, dose, note, days, times in meds:
            doc = {
                "recipient_id": rid, "medication": med, "dosage": dose, "instructions": note,
                "dosage_translated": "", "instructions_translated": "", "status": "active",
                "schedule": [{"day": d, "time": t} for d in days for t in times],
                "active_since": datetime.now(timezone.utc) - timedelta(minutes=1),
            }
            doc["message"] = messages.build(doc, language)
            db.prescriptions.insert_one(doc)
    print(f"Demo account ready: {EMAIL} / {PASSWORD}")


if __name__ == "__main__":
    main()
