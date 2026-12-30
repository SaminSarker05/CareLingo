"""All settings, read once from backend/.env or the environment."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    raise RuntimeError("SECRET_KEY must be at least 32 characters. Run `npm run setup` to create backend/.env.")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27018")
DB_NAME = os.getenv("DB_NAME", "carelingo")
PORT = int(os.getenv("PORT", "5001"))
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

CALL_PROVIDER = os.getenv("CALL_PROVIDER", "simulated")
if CALL_PROVIDER not in {"simulated", "twilio"}:
    raise RuntimeError("CALL_PROVIDER must be 'simulated' or 'twilio'")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")
if CALL_PROVIDER == "twilio" and not all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER]):
    raise RuntimeError("CALL_PROVIDER=twilio needs TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER")

GRACE_MINUTES = 10  # how late a reminder may still ring after downtime
RING_SECONDS = 90   # how long a simulated call rings before it counts as missed
