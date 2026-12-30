"""Real phone calls. Twilio reports acceptance only, so the status is 'placed', not 'answered'."""
import logging

from twilio.http.http_client import TwilioHttpClient
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse

import config

log = logging.getLogger(__name__)


def twiml(segments: list[dict]) -> str:
    response = VoiceResponse()
    for repeat in range(2):
        if repeat:
            response.pause(length=1)
        for segment in segments:
            response.say(segment["text"], language=segment["lang"])
    return response.to_xml()


def place(phone: str, segments: list[dict]) -> tuple[str, str | None]:
    try:
        client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN, http_client=TwilioHttpClient(timeout=10))
        call = client.calls.create(to=phone, from_=config.TWILIO_PHONE_NUMBER, twiml=twiml(segments))
        return "placed", call.sid
    except Exception as exc:
        log.error("Twilio call failed: %s", type(exc).__name__)
        return "failed", None
