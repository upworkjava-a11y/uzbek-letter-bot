import json
from pathlib import Path

from bot.converters.html_conv import convert_html
from bot.converters.json_conv import convert_json


def test_json_values_only(tmp_path: Path):
    src = tmp_path / "a.json"
    dst = tmp_path / "a_converted.json"
    src.write_text(
        json.dumps({"shahar": "yangi shahar", "n": 1}, ensure_ascii=False),
        encoding="utf-8",
    )
    convert_json(src, dst, convert_keys=False)
    data = json.loads(dst.read_text(encoding="utf-8"))
    assert "shahar" in data  # key unchanged
    assert data["shahar"] == "yangi şahar"
    assert data["n"] == 1


def test_html_text_only(tmp_path: Path):
    src = tmp_path / "a.html"
    dst = tmp_path / "a_converted.html"
    src.write_text(
        '<html><body><p class="shahar">chiroyli shahar</p>'
        '<script>var shahar="x"</script></body></html>',
        encoding="utf-8",
    )
    convert_html(src, dst, convert_code_blocks=False)
    out = dst.read_text(encoding="utf-8")
    assert 'class="shahar"' in out
    assert "çiroyli şahar" in out
    assert 'var shahar="x"' in out  # script skipped
