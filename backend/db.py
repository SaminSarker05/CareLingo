import os
import certifi
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

_client: MongoClient | None = None


def get_db():
    global _client
    if _client is None:
        conn = (
            f"mongodb+srv://A:{os.getenv('DB_PASSWORD')}@cluster0.xks5p.mongodb.net/"
            f"?retryWrites=true&w=majority&appName=Cluster0"
        )
        _client = MongoClient(conn, tlsCAFile=certifi.where())
    return _client["devfest"]
