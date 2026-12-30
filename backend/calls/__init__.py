"""Places a reminder call through the configured provider."""
import config


def get_provider():
    if config.CALL_PROVIDER == "twilio":
        from calls import twilio_provider
        return twilio_provider
    from calls import simulated
    return simulated
