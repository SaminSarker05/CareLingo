"""All settings, read once from backend/.env or the environment."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

PRODUCTION = os.getenv("APP_ENV") == "production"
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    raise RuntimeError("SECRET_KEY must be at least 32 characters. Run `npm run setup` to create backend/.env.")

MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
DB_NAME = os.getenv("DB_NAME", "carelingo")
PORT = int(os.getenv("PORT", "5001"))
SIGNUP_CODE = os.getenv("SIGNUP_CODE", "").strip()  # blank = anyone who can reach the site may sign up

if PRODUCTION:
    if DEBUG:
        raise RuntimeError("DEBUG must be off in production")
    if not MONGODB_URI:
        raise RuntimeError("MONGODB_URI is required in production")
    if len(SIGNUP_CODE) < 8:
        raise RuntimeError("SIGNUP_CODE of at least 8 characters is required in production")
MONGODB_URI = MONGODB_URI or "mongodb://127.0.0.1:27018"

CALL_PROVIDER = os.getenv("CALL_PROVIDER", "").strip() or "simulated"
if CALL_PROVIDER not in {"simulated", "twilio"}:
    raise RuntimeError("CALL_PROVIDER must be 'simulated' or 'twilio'")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")
# Where Twilio fetches a call's words. Render provides its own address. Blank = send them with the request,
# which paid Twilio accounts accept but trials refuse.
PUBLIC_URL = (os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL", "")).rstrip("/")
if CALL_PROVIDER == "twilio" and not all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER]):
    raise RuntimeError("CALL_PROVIDER=twilio needs TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER")

GRACE_MINUTES = 10  # how late a reminder may still go out after downtime
WAIT_MINUTES = 10   # how long a simulated call waits for an open browser tab, or for its turn
RING_SECONDS = 90   # how long it then rings before it counts as missed
MAX_PEOPLE = 20     # per account
MAX_MEDICATIONS = 30  # per person
