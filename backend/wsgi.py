"""Entry point for servers: gunicorn --chdir backend --workers 1 --threads 8 wsgi:app

Keep one worker and no --preload: the scheduler is a thread inside this process.
"""
from app import app  # noqa: F401
from scheduler import start_when_database_is_ready

start_when_database_is_ready()
