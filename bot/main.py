"""Entry point: Uzbek Letter Converter Telegram bot."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

# Allow `python -m bot.main` and `python bot/main.py` from project root
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from telegram.ext import Application, CommandHandler, MessageHandler, filters

from bot.config import ADMIN_IDS, BOT_TOKEN
from bot.handlers import (
    cmd_help,
    cmd_map,
    cmd_myid,
    cmd_start,
    cmd_stats,
    cmd_stop,
    on_document,
    on_photo,
    on_text,
)
from bot.users_db import init_users_db


def main() -> None:
    logging.basicConfig(
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        level=logging.INFO,
    )
    if not BOT_TOKEN:
        raise SystemExit(
            "BOT_TOKEN topilmadi. .env fayliga BotFather tokenini yozing "
            "(qarang: .env.example)."
        )

    init_users_db()
    if not ADMIN_IDS:
        logging.getLogger(__name__).warning(
            "ADMIN_IDS bo‘sh — /stats ishlamaydi. .env ga o‘z Telegram id yozing."
        )

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("map", cmd_map))
    app.add_handler(CommandHandler("stop", cmd_stop))
    app.add_handler(CommandHandler("stats", cmd_stats))
    app.add_handler(CommandHandler("myid", cmd_myid))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    app.add_handler(MessageHandler(filters.Document.ALL, on_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))

    logging.getLogger(__name__).info("Bot ishga tushdi…")
    app.run_polling(allowed_updates=["message"])


if __name__ == "__main__":
    main()
