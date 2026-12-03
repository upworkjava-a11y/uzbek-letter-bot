"""Entry point: Uzbek Letter Converter Telegram bot."""
from __future__ import annotations

import asyncio
import logging
import os
import sys
from pathlib import Path

# Allow `python -m bot.main` and `python bot/main.py` from project root
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from telegram import Update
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


def _build_app() -> Application:
    app = Application.builder().token(BOT_TOKEN).updater(None).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("map", cmd_map))
    app.add_handler(CommandHandler("stop", cmd_stop))
    app.add_handler(CommandHandler("stats", cmd_stats))
    app.add_handler(CommandHandler("myid", cmd_myid))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    app.add_handler(MessageHandler(filters.Document.ALL, on_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    return app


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

    # Render free web service: webhook + /healthcheck (needs inbound HTTP).
    # Local / VPS: long polling.
    render_url = (os.getenv("RENDER_EXTERNAL_URL") or os.getenv("WEBHOOK_URL") or "").rstrip(
        "/"
    )
    if render_url:
        asyncio.run(_run_webhook(render_url))
    else:
        _run_polling()


def _run_polling() -> None:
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
    logging.getLogger(__name__).info("Bot ishga tushdi (polling)…")
    app.run_polling(allowed_updates=["message"])


async def _run_webhook(base_url: str) -> None:
    from starlette.applications import Starlette
    from starlette.requests import Request
    from starlette.responses import PlainTextResponse, Response
    from starlette.routing import Route
    import uvicorn

    application = _build_app()
    port = int(os.getenv("PORT", "10000"))
    path = os.getenv("WEBHOOK_PATH", "telegram").strip("/") or "telegram"
    webhook_url = f"{base_url}/{path}"

    await application.bot.set_webhook(url=webhook_url, allowed_updates=["message"])

    async def telegram(request: Request) -> Response:
        data = await request.json()
        update = Update.de_json(data, application.bot)
        await application.update_queue.put(update)
        return Response()

    async def health(_: Request) -> PlainTextResponse:
        return PlainTextResponse("ok")

    starlette_app = Starlette(
        routes=[
            Route(f"/{path}", telegram, methods=["POST"]),
            Route("/healthcheck", health, methods=["GET"]),
            Route("/", health, methods=["GET"]),
        ]
    )
    webserver = uvicorn.Server(
        config=uvicorn.Config(
            app=starlette_app,
            host="0.0.0.0",
            port=port,
            use_colors=False,
            log_level="info",
        )
    )

    logging.getLogger(__name__).info(
        "Bot ishga tushdi (webhook) %s port=%s", webhook_url, port
    )
    async with application:
        await application.start()
        await webserver.serve()
        await application.stop()


if __name__ == "__main__":
    main()
