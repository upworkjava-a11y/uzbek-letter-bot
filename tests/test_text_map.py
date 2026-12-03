from bot.converters.text import convert_uzbek_letters


def test_prompt_example_1():
    inp = "Oʻzbekistonning yangi shaharlari va chiroyli gʻoyalar"
    exp = "Özbekistonning yangi şaharlari va çiroyli ğoyalar"
    assert convert_uzbek_letters(inp) == exp


def test_prompt_example_2():
    # "ch" inside "...chi" also becomes "ç" (rule is letter-based)
    inp = "SHARTNOMA / Chakana / o'qituvchi / G'ildirak"
    exp = "ŞARTNOMA / Çakana / öqituvçi / Ğildirak"
    assert convert_uzbek_letters(inp) == exp


def test_acceptance_phrase():
    inp = "o‘qituvchi shahar chiroy g‘oya"
    exp = "öqituvçi şahar çiroy ğoya"
    assert convert_uzbek_letters(inp) == exp


def test_case_variants():
    assert convert_uzbek_letters("sh Shah SH") == "ş Şah Ş"
    assert convert_uzbek_letters("ch Ch CH") == "ç Ç Ç"
    assert convert_uzbek_letters("Sharq CHORAK") == "Şarq ÇORAK"


def test_apostrophe_variants():
    for mod in ["ʻ", "ʼ", "'", "‘", "’", "`"]:
        assert convert_uzbek_letters(f"o{mod}qish") == "öqiş"
        assert convert_uzbek_letters(f"O{mod}zbek") == "Özbek"
        assert convert_uzbek_letters(f"g{mod}oya") == "ğoya"
        assert convert_uzbek_letters(f"G{mod}oya") == "Ğoya"


def test_idempotent():
    s = "Özbekistonning yangi şaharlari va çiroyli ğoyalar"
    assert convert_uzbek_letters(s) == s
    raw = "shahar chiroy o'qish g'oya"
    once = convert_uzbek_letters(raw)
    assert convert_uzbek_letters(once) == once


def test_leave_non_letters():
    s = "123 https://example.com email@x.com <b>ok</b> {\"a\":1}"
    assert convert_uzbek_letters(s) == s


def test_empty():
    assert convert_uzbek_letters("") == ""
    assert convert_uzbek_letters("a") == "a"
