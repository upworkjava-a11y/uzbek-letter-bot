"""Convert Uzbek letters in HTML text nodes only."""
from __future__ import annotations

from pathlib import Path

from bs4 import BeautifulSoup, NavigableString

from bot.converters.text import convert_uzbek_letters

_SKIP_TAGS = frozenset({"script", "style", "code", "pre"})


def convert_html(
    src: Path,
    dst: Path,
    *,
    convert_code_blocks: bool = False,
) -> Path:
    raw = src.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(raw, "lxml")
    skip = set() if convert_code_blocks else _SKIP_TAGS

    for node in soup.find_all(string=True):
        if not isinstance(node, NavigableString):
            continue
        parent = node.parent
        if parent is not None and parent.name in skip:
            continue
        text = str(node)
        if not text or not text.strip():
            continue
        new = convert_uzbek_letters(text)
        if new != text:
            node.replace_with(new)

    dst.parent.mkdir(parents=True, exist_ok=True)
    # Prefer html output; lxml may wrap fragments — keep as produced
    out = str(soup)
    dst.write_text(out, encoding="utf-8")
    return dst
