"""Convert Uzbek letters in text-layer PDFs via PyMuPDF."""
from __future__ import annotations

import os
from pathlib import Path

import fitz  # PyMuPDF

from bot.converters.text import convert_uzbek_letters


class PdfNoTextError(ValueError):
    """PDF has no extractable text layer."""


def _find_unicode_font() -> str | None:
    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def convert_pdf(src: Path, dst: Path) -> Path:
    """
    Extract text, convert letters, write:
      - dst (.pdf) rebuilt pages with converted text
      - dst.with_suffix('.txt') always (reliable Unicode)
    """
    doc = fitz.open(str(src))
    try:
        if doc.is_encrypted and not doc.authenticate(""):
            raise ValueError("PDF shifrlangan (encrypted). Ochib bo‘lmadi.")

        pages_text: list[str] = []
        for page in doc:
            pages_text.append(page.get_text("text"))

        if not any(t.strip() for t in pages_text):
            raise PdfNoTextError("PDF matn qatlami yo‘q (OCR yo‘q v1).")

        converted_pages = [convert_uzbek_letters(t) for t in pages_text]
        txt_path = dst.with_suffix(".txt")
        txt_path.write_text("\n".join(converted_pages), encoding="utf-8")

        fontfile = _find_unicode_font()
        out = fitz.open()
        for text in converted_pages:
            # Match original page size when possible
            page = out.new_page(width=595, height=842)  # A4
            rect = fitz.Rect(40, 40, page.rect.width - 40, page.rect.height - 40)
            if fontfile:
                page.insert_textbox(
                    rect,
                    text or " ",
                    fontfile=fontfile,
                    fontsize=11,
                    align=fitz.TEXT_ALIGN_LEFT,
                )
            else:
                page.insert_textbox(rect, text or " ", fontsize=11)

        dst.parent.mkdir(parents=True, exist_ok=True)
        out.save(str(dst))
        out.close()
        return dst
    finally:
        doc.close()
