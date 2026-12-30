"""Entry point for servers, run from the project folder so gunicorn.conf.py starts the scheduler:

    gunicorn --chdir backend --workers 1 --threads 8 wsgi:app
"""
from app import app  # noqa: F401
