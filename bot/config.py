from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
MAX_FILE_MB = float(os.getenv("MAX_FILE_MB", "20"))
CONVERT_JSON_KEYS = os.getenv("CONVERT_JSON_KEYS", "false").lower() in ("1", "true", "yes")
CONVERT_HTML_CODE_BLOCKS = os.getenv("CONVERT_HTML_CODE_BLOCKS", "false").lower() in (
    "1",
    "true",
    "yes",
)
ACTIVE_DAYS = int(os.getenv("ACTIVE_DAYS", "30"))

# Comma-separated Telegram numeric user ids, e.g. 123456789,987654321
ADMIN_IDS = {
    int(x.strip())
    for x in os.getenv("ADMIN_IDS", "").split(",")
    if x.strip().isdigit()
}

SUPPORTED_EXT = {".pdf", ".docx", ".html", ".htm", ".json", ".txt"}


def is_admin(user_id: int | None) -> bool:
    if user_id is None:
        return False
    if not ADMIN_IDS:
        # If not configured, treat nobody as admin (set ADMIN_IDS in .env)
        return False
    return user_id in ADMIN_IDS
