"""Core Uzbek Latin → Ş/Ç/Ö/Ğ letter converter."""
from __future__ import annotations

import re

# Apostrophe / turned-comma variants used after O and G in Uzbek Latin
_MOD = r"[ʻʼ''\u2018\u2019`]"

# Digraphs first (Sh, Ch), then Oʻ / Gʻ
_SH_RE = re.compile(r"Sh|SH|sh")
_CH_RE = re.compile(r"Ch|CH|ch")
_O_RE = re.compile(rf"(O|o){_MOD}")
_G_RE = re.compile(rf"(G|g){_MOD}")


def _sub_sh(m: re.Match[str]) -> str:
    s = m.group(0)
    if s == "sh":
        return "ş"
    return "Ş"  # Sh or SH


def _sub_ch(m: re.Match[str]) -> str:
    s = m.group(0)
    if s == "ch":
        return "ç"
    return "Ç"  # Ch or CH


def _sub_o(m: re.Match[str]) -> str:
    return "ö" if m.group(1) == "o" else "Ö"


def _sub_g(m: re.Match[str]) -> str:
    return "ğ" if m.group(1) == "g" else "Ğ"


def convert_uzbek_letters(text: str) -> str:
    """
    Convert Uzbek Latin digraphs/letters:
      Sh/SH/sh → Ş/Ş/ş
      Ch/CH/ch → Ç/Ç/ç
      Oʻ/oʻ (+ apostrophe variants) → Ö/ö
      Gʻ/gʻ (+ apostrophe variants) → Ğ/ğ

    Idempotent on already-converted text. Deterministic.
    """
    if not text:
        return text
    out = _SH_RE.sub(_sub_sh, text)
    out = _CH_RE.sub(_sub_ch, out)
    out = _O_RE.sub(_sub_o, out)
    out = _G_RE.sub(_sub_g, out)
    return out
