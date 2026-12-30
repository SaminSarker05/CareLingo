"""Rate limits, kept in memory: the app runs as a single process."""
from flask import request
from flask_limiter import Limiter

import config


def visitor() -> str:
    # In production every request arrives through Cloudflare, which overwrites this header with
    # the visitor's real address. X-Forwarded-For can be forged, so it is never used.
    if config.PRODUCTION and (address := request.headers.get("CF-Connecting-IP")):
        return address
    return request.remote_addr or "unknown"


limiter = Limiter(key_func=visitor, storage_uri="memory://")
