"""The call rings in the guardian's open browser tab, which asks for the next waiting call."""


def place(phone: str, segments: list[dict], call_id: str) -> tuple[str, str | None, str | None]:
    return "waiting", None, None
