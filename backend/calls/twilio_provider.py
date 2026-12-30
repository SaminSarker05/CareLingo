"""Real phone calls. Twilio reports acceptance only, so the status is 'placed', not 'answered'."""
import logging
import re

from twilio.base.exceptions import TwilioRestException
from twilio.http.http_client import TwilioHttpClient
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse

import config
from auth import create_call_token

log = logging.getLogger(__name__)


# https://www.twilio.com/docs/api/errors
_REASONS = {
    20003: "the Account SID or Auth Token is wrong",
    21210: "TWILIO_PHONE_NUMBER isn't a number this Twilio account can call from",
    21211: "the person's phone number isn't valid",
    21212: "TWILIO_PHONE_NUMBER isn't a valid number",
    21215: "this Twilio account isn't allowed to call that country",
    21219: "a trial account can only call numbers verified in Twilio",
}


def twiml(segments: list[dict]) -> str:
    response = VoiceResponse()
    for repeat in range(2):
        if repeat:
            response.pause(length=1)
        for segment in segments:
            response.say(segment["text"], language=segment["lang"])
    return response.to_xml()


def place(phone: str, segments: list[dict], call_id: str) -> tuple[str, str | None, str | None]:
    """-> (status, call id, reason it failed)"""
    try:
        client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN, http_client=TwilioHttpClient(timeout=10))
        words = ({"url": f"{config.PUBLIC_URL}/api/calls/words/{create_call_token(call_id)}"} if config.PUBLIC_URL
                 else {"twiml": twiml(segments)})
        call = client.calls.create(to=phone, from_=config.TWILIO_PHONE_NUMBER, **words)
        return "placed", call.sid, None
    except TwilioRestException as exc:
        # Twilio's message can contain the patient's phone number, and ours the link to the call's words
        detail = re.sub(r"https?://\S+", "[link]", str(exc.msg))
        detail = re.sub(r"\+?\d[\d\s().-]{5,}\d", "[number]", detail)[:300]
        log.error("Twilio refused the call: error %s, HTTP %s: %s", exc.code, exc.status, detail)
        return "failed", None, f"Twilio refused the call: {_REASONS.get(exc.code, detail)} (error {exc.code})"
    except Exception as exc:
        log.error("Twilio call failed: %s", type(exc).__name__)
        return "failed", None, "Couldn't reach Twilio"
