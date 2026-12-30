"""The call rings in the guardian's open browser tab, which polls for it."""


def place(phone: str, segments: list[dict]) -> tuple[str, str | None]:
    return "ringing", None
