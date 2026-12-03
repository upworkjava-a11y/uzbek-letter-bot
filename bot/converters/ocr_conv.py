"""Extract text from images via RapidOCR, then caller converts letters."""
from __future__ import annotations

import logging
import re
import statistics
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

logger = logging.getLogger(__name__)


class OcrNoTextError(ValueError):
    """No text detected in image."""


_LOWER = r"a-zçğıöşáäéíóúý"
_UPPER = r"A-ZÇĞİÖŞÁÄÉÍÓÚÝ"
_CAMEL_RE = re.compile(rf"(?<=[{_LOWER}])(?=[{_UPPER}])")
_DIGIT_LETTER_RE = re.compile(
    rf"(?<=\d)(?=[{_UPPER}{_LOWER}])|(?<=[{_LOWER}{_UPPER}])(?=\d)"
)
_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")


def fix_ocr_spacing(text: str) -> str:
    """Fix CamelCase glue: IbrohimZayni → Ibrohim Zayni."""
    if not text:
        return text
    out = _CAMEL_RE.sub(" ", text)
    out = _DIGIT_LETTER_RE.sub(" ", out)
    lines = [_MULTI_SPACE_RE.sub(" ", ln).strip() for ln in out.splitlines()]
    return "\n".join(lines).strip()


def _box_metrics(box) -> tuple[float, float, float, float, float, float]:
    """x0, y0, x1, y1, y_center, height."""
    xs = [float(p[0]) for p in box]
    ys = [float(p[1]) for p in box]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    h = max(y1 - y0, 1.0)
    return x0, y0, x1, y1, (y0 + y1) / 2.0, h


def _join_ocr_items(items: list) -> str:
    """
    Reading-order join tuned for DENSE text pages:
    - cluster by y_center with adaptive threshold (median box height)
    - space between boxes on same line
    - newline between lines
    """
    parsed: list[tuple[str, tuple[float, float, float, float, float, float]]] = []
    for item in items:
        if not item or len(item) < 2:
            continue
        text = (item[1] or "").strip()
        if not text:
            continue
        parsed.append((text, _box_metrics(item[0])))

    if not parsed:
        return ""

    heights = [m[5] for _, m in parsed]
    med_h = statistics.median(heights) if heights else 12.0
    # Dense pages: stricter line break (smaller threshold)
    dense = len(parsed) >= 25
    # Same line if y_centers within this distance
    line_thresh = med_h * (0.45 if dense else 0.65)

    # Sort by y then x
    parsed.sort(key=lambda t: (t[1][4], t[1][0]))

    lines: list[list[tuple[str, tuple]]] = []
    line_ys: list[float] = []  # running mean y of each line

    for text, m in parsed:
        yc = m[4]
        placed = False
        for i, ly in enumerate(line_ys):
            if abs(yc - ly) <= line_thresh:
                lines[i].append((text, m))
                # update mean y
                n = len(lines[i])
                line_ys[i] = (ly * (n - 1) + yc) / n
                placed = True
                break
        if not placed:
            lines.append([(text, m)])
            line_ys.append(yc)

    # Sort lines by mean y; words by x
    order = sorted(range(len(lines)), key=lambda i: line_ys[i])
    out_lines: list[str] = []
    for i in order:
        row = sorted(lines[i], key=lambda t: t[1][0])
        # Drop near-duplicate boxes (same text, heavily overlapping) — dense OCR noise
        cleaned: list[str] = []
        prev_m = None
        for text, m in row:
            if prev_m is not None:
                # overlap horizontally a lot and similar text → skip duplicate
                px0, _, px1, _, _, _ = prev_m
                x0, _, x1, _, _, _ = m
                overlap = min(px1, x1) - max(px0, x0)
                min_w = max(min(px1 - px0, x1 - x0), 1.0)
                if overlap / min_w > 0.7 and cleaned and cleaned[-1] == text:
                    continue
            cleaned.append(text)
            prev_m = m
        out_lines.append(" ".join(cleaned))

    return fix_ocr_spacing("\n".join(out_lines))


def _prepare_image(path: Path) -> tuple[Path, bool]:
    """
    Preprocess for OCR.
    Returns (prepared_path, dense_guess).
    Dense full-page text: lighter processing (heavy filters merge word gaps).
    Sparse / large-font: stronger upscale + contrast.
    """
    with Image.open(path) as img:
        img = img.convert("RGB")
        w, h = img.size
        pixels = w * h

        # Heuristic: very large resolution photos of documents are often dense
        # Final dense flag also uses OCR box count later; here only prep choice
        # Prefer mild prep for big images (user said large image works; dense fails)
        mild = pixels >= 1_500_000 or max(w, h) >= 1600

        if not mild and max(w, h) < 1400:
            img = img.resize((w * 2, h * 2), Image.Resampling.LANCZOS)

        img = ImageOps.autocontrast(img, cutoff=0.5 if mild else 1)
        if mild:
            # Dense page: gentle contrast only — avoid MedianFilter (kills spaces)
            img = ImageEnhance.Contrast(img).enhance(1.15)
            img = ImageEnhance.Sharpness(img).enhance(1.15)
        else:
            img = ImageEnhance.Contrast(img).enhance(1.35)
            img = ImageEnhance.Sharpness(img).enhance(1.4)

        out = path.with_name(path.stem + "_ocrprep.png")
        img.save(out, format="PNG")
        return out, mild


@lru_cache(maxsize=1)
def _engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()


def extract_text_from_image(path: Path) -> str:
    """
    OCR image → plain text (spacing/line aware for dense pages).
    Does not convert Uzbek letters; caller runs convert_uzbek_letters().
    """
    ocr_path, _mild = _prepare_image(path)
    engine = _engine()
    result, _ = engine(str(ocr_path))

    if not result:
        raise OcrNoTextError("Rasmda matn topilmadi.")

    joined = _join_ocr_items(result).strip()
    if not joined:
        raise OcrNoTextError("Rasmda matn topilmadi.")

    logger.info(
        "OCR boxes=%s chars=%s dense_boxes=%s",
        len(result),
        len(joined),
        len(result) >= 25,
    )
    return joined
