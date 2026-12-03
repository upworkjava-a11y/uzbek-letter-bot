"""Convert Uzbek letters inside .docx while preserving structure."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

from bot.converters.text import convert_uzbek_letters


def _convert_paragraph(paragraph: Paragraph) -> None:
    # Convert per-run (keeps most formatting). Digraphs spanning runs are rare.
    for run in paragraph.runs:
        if run.text:
            new = convert_uzbek_letters(run.text)
            if new != run.text:
                run.text = new


def _convert_paragraphs(paragraphs) -> None:
    for p in paragraphs:
        _convert_paragraph(p)


def convert_docx(src: Path, dst: Path) -> Path:
    doc = Document(str(src))
    _convert_paragraphs(doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                _convert_paragraphs(cell.paragraphs)
    for section in doc.sections:
        if section.header:
            _convert_paragraphs(section.header.paragraphs)
        if section.footer:
            _convert_paragraphs(section.footer.paragraphs)
    dst.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(dst))
    return dst
