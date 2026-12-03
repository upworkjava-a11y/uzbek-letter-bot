"""Telegram handlers for Uzbek letter converter bot."""
from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import ContextTypes

from bot.config import (
    ACTIVE_DAYS,
    CONVERT_HTML_CODE_BLOCKS,
    CONVERT_JSON_KEYS,
    MAX_FILE_MB,
    SUPPORTED_EXT,
    is_admin,
)
from bot.converters.docx_conv import convert_docx
from bot.converters.html_conv import convert_html
from bot.converters.json_conv import convert_json
from bot.converters.ocr_conv import OcrNoTextError, extract_text_from_image
from bot.converters.pdf_conv import PdfNoTextError, convert_pdf
from bot.converters.text import convert_uzbek_letters
from bot.users_db import get_stats, opt_out, touch_user

logger = logging.getLogger(__name__)

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}

START_TEXT = (
    "👋 Assalomu alaykum!\n\n"
    "Bu bot *eski oʻzbek harflarini yangisiga* almashtiradi:\n"
    "`Sh → Ş` · `Ch → Ç` · `Oʻ → Ö` · `Gʻ → Ğ`\n\n"
    "📌 *Nima qilish kerak?*\n"
    "• Matn *yozing*, yoki\n"
    "• Shu tipdagi *fayllarni yuboring* — biz yangi harflarga oʻzgartirib beramiz:\n\n"
    "📄 Word (`.docx`)\n"
    "📕 PDF (`.pdf`)\n"
    "📝 TXT / HTML / JSON\n"
    "🖼 Rasm (matnli foto)\n\n"
    "Misol:\n"
    "`shahar chiroy` → `şahar çiroy`\n\n"
    "Yordam: /help · Xarita: /map"
)

HELP_TEXT = (
    "✅ *Oddiy qoida*\n"
    "Matn yozing *yoki* fayl/rasm yuboring — bot faqat harflarni almashtiradi "
    "(`Sh/Ch/Oʻ/Gʻ` → `Ş/Ç/Ö/Ğ`), qolganini saqlaydi.\n\n"
    "📁 *Qabul qilinadiganlar*\n"
    "• Oddiy matn (shu yerga yozing)\n"
    "• Word, PDF, TXT, HTML, JSON\n"
    "• Rasm — avval matn o‘qiladi, keyin harflar oʻzgartiriladi\n\n"
    "⚠️ *Rasm haqida*\n"
    "Rasm 100% aniq bo‘lmasligi mumkin. Aniq natija uchun matn yoki Word/PDF yuboring.\n\n"
    "🧪 *Misollar*\n"
    "`o‘qituvchi shahar` → `öqituvçi şahar`\n"
    "`g‘oya chiroy` → `ğoya çiroy`\n\n"
    "Boshqa: /map · /stop"
)

MAP_TEXT = (
    "🗺 *Harflar xaritasi*\n\n"
    "`Sh / SH / sh`  →  `Ş / Ş / ş`\n"
    "`Ch / CH / ch`  →  `Ç / Ç / ç`\n"
    "`Oʻ / O' / o‘`  →  `Ö / ö`\n"
    "`Gʻ / G' / g‘`  →  `Ğ / ğ`\n\n"
    "Matn yozing yoki fayl yuboring — shu almashtirish qilinadi."
)


def _track(update: Update, *, is_start: bool = False) -> None:
    user = update.effective_user
    chat = update.effective_chat
    if not user or not chat:
        return
    touch_user(
        chat.id,
        username=user.username,
        first_name=user.first_name,
        is_start=is_start,
    )


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    _track(update, is_start=True)
    await update.message.reply_text(START_TEXT, parse_mode="Markdown")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    _track(update)
    await update.message.reply_text(HELP_TEXT, parse_mode="Markdown")


async def cmd_map(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    _track(update)
    await update.message.reply_text(MAP_TEXT, parse_mode="Markdown")


async def cmd_stop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if chat:
        opt_out(chat.id)
    await update.message.reply_text(
        "To‘xtatildi. Boshqa e’lonlar yuborilmaydi.\n"
        "Qayta yoqish uchun /start bosing."
    )


async def cmd_myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show this chat's Telegram numeric id (to put in ADMIN_IDS)."""
    user = update.effective_user
    _track(update)
    await update.message.reply_text(
        f"Sizning Telegram id: `{user.id if user else '?'}`\n"
        f"Shu raqamni `.env` dagi ADMIN_IDS ga yozing, keyin botni restart qiling.",
        parse_mode="Markdown",
    )


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not is_admin(user.id if user else None):
        uid = user.id if user else "?"
        await update.message.reply_text(
            f"Faqat admin uchun.\n"
            f"Sizning id: {uid}\n"
            f".env → ADMIN_IDS={uid} qilib botni qayta ishga tushiring.\n"
            f"Yoki /myid bosing."
        )
        return
    s = get_stats(ACTIVE_DAYS)
    await update.message.reply_text(
        "👥 *Statistika*\n"
        f"Jami foydalanuvchilar: *{s['total']}*\n"
        f"Aktiv ({s['active_days']} kun): *{s['active']}*\n"
        f"/stop (opt-out): *{s['opted_out']}*",
        parse_mode="Markdown",
    )


def _split_telegram(text: str, limit: int = 4096) -> list[str]:
    if len(text) <= limit:
        return [text]
    parts: list[str] = []
    buf = text
    while buf:
        parts.append(buf[:limit])
        buf = buf[limit:]
    return parts


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.message
    if not msg or not msg.text:
        return
    # Ignore commands (handled separately)
    if msg.text.startswith("/"):
        return
    _track(update)
    out = convert_uzbek_letters(msg.text)
    for chunk in _split_telegram(out):
        await msg.reply_text(chunk)


async def _reply_ocr_converted(msg, context: ContextTypes.DEFAULT_TYPE, file_id: str, suffix: str = ".jpg") -> None:
    await msg.chat.send_action(ChatAction.TYPING)
    with tempfile.TemporaryDirectory(prefix="uzbot_ocr_") as tmp:
        tmp_path = Path(tmp)
        src = tmp_path / f"image{suffix}"
        tg_file = await context.bot.get_file(file_id)
        await tg_file.download_to_drive(custom_path=str(src))
        try:
            raw = extract_text_from_image(src)
        except OcrNoTextError as e:
            await msg.reply_text(str(e))
            return
        except Exception:
            logger.exception("OCR failed")
            await msg.reply_text("OCR xatosi. Aniqroq rasm yuboring.")
            return

        out = convert_uzbek_letters(raw)
        header = "📷 OCR + konvertatsiya (tekshirib chiqing):\n\n"
        chunks = _split_telegram(header + out)
        for chunk in chunks:
            await msg.reply_text(chunk)

        # Also send .txt for long results
        if len(out) > 500:
            txt = tmp_path / "ocr_converted.txt"
            txt.write_text(out, encoding="utf-8")
            with txt.open("rb") as f:
                await msg.reply_document(document=f, filename="ocr_converted.txt")


async def on_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.message
    if not msg or not msg.photo:
        return
    _track(update)
    photo = msg.photo[-1]  # largest
    await _reply_ocr_converted(msg, context, photo.file_id, suffix=".jpg")
    if msg.caption:
        await msg.reply_text(
            "Caption:\n" + convert_uzbek_letters(msg.caption)
        )


def _converted_name(name: str) -> str:
    p = Path(name)
    return f"{p.stem}_converted{p.suffix}"


async def on_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.message
    if not msg or not msg.document:
        return
    _track(update)

    doc = msg.document
    filename = doc.file_name or "file.bin"
    ext = Path(filename).suffix.lower()
    size = doc.file_size or 0
    max_bytes = int(MAX_FILE_MB * 1024 * 1024)

    if size > max_bytes:
        await msg.reply_text(f"Fayl juda katta. Maks: {MAX_FILE_MB} MB.")
        return

    # Image sent as document → OCR → text
    if ext in IMAGE_EXT:
        await _reply_ocr_converted(msg, context, doc.file_id, suffix=ext)
        return

    if ext not in SUPPORTED_EXT:
        await msg.reply_text(
            "Qo‘llab-quvvatlanmaydi. Yuboring: rasm / .pdf .docx .html .json .txt"
        )
        return

    await msg.chat.send_action(ChatAction.UPLOAD_DOCUMENT)

    caption_out = None
    if msg.caption:
        caption_out = convert_uzbek_letters(msg.caption)

    with tempfile.TemporaryDirectory(prefix="uzbot_") as tmp:
        tmp_path = Path(tmp)
        src = tmp_path / filename
        tg_file = await context.bot.get_file(doc.file_id)
        await tg_file.download_to_drive(custom_path=str(src))

        out_name = _converted_name(filename)
        dst = tmp_path / out_name
        extra_txt: Path | None = None

        try:
            if ext == ".txt":
                text = src.read_text(encoding="utf-8", errors="replace")
                dst.write_text(convert_uzbek_letters(text), encoding="utf-8")
            elif ext == ".docx":
                convert_docx(src, dst)
            elif ext in (".html", ".htm"):
                convert_html(src, dst, convert_code_blocks=CONVERT_HTML_CODE_BLOCKS)
            elif ext == ".json":
                convert_json(src, dst, convert_keys=CONVERT_JSON_KEYS)
            elif ext == ".pdf":
                convert_pdf(src, dst)
                candidate = dst.with_suffix(".txt")
                if candidate.exists():
                    extra_txt = candidate
            else:
                await msg.reply_text("Noma’lum format.")
                return
        except PdfNoTextError as e:
            await msg.reply_text(str(e))
            return
        except Exception:
            logger.exception("convert failed: %s", filename)
            await msg.reply_text("Konvertatsiya xatosi. Faylni tekshiring.")
            return

        with dst.open("rb") as f:
            await msg.reply_document(
                document=f,
                filename=out_name,
                caption=(caption_out[:1024] if caption_out else None),
            )
        if extra_txt is not None and extra_txt.exists():
            with extra_txt.open("rb") as f:
                await msg.reply_document(
                    document=f,
                    filename=extra_txt.name,
                    caption="PDF matn (Unicode .txt)",
                )
