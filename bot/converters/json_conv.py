"""Convert Uzbek letters in JSON string values (keys unchanged by default)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from bot.converters.text import convert_uzbek_letters


def _walk(obj: Any, *, convert_keys: bool) -> Any:
    if isinstance(obj, str):
        return convert_uzbek_letters(obj)
    if isinstance(obj, list):
        return [_walk(x, convert_keys=convert_keys) for x in obj]
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            new_k = convert_uzbek_letters(k) if convert_keys and isinstance(k, str) else k
            out[new_k] = _walk(v, convert_keys=convert_keys)
        return out
    return obj


def convert_json(
    src: Path,
    dst: Path,
    *,
    convert_keys: bool = False,
) -> Path:
    data = json.loads(src.read_text(encoding="utf-8"))
    converted = _walk(data, convert_keys=convert_keys)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(
        json.dumps(converted, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return dst
