from pathlib import Path
import json
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3")
MAX_ARTICLES_PER_RUN = int(os.getenv("MAX_ARTICLES_PER_RUN", "10"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "120"))
DB_PATH = ROOT / "data" / "polymath.db"
OUTPUT_DIR = ROOT / "output"
FEEDS_PATH = ROOT / "feeds.json"


def load_feeds():
    with FEEDS_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)
