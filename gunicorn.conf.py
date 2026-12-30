"""Loaded automatically by gunicorn when it starts in this folder."""


def post_worker_init(_worker):
    # Start reminders inside the process that serves the site. Render turns on gunicorn's
    # --preload by default, and anything started on import would then run in a different process.
    from scheduler import start_when_database_is_ready

    start_when_database_is_ready()
