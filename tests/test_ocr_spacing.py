from bot.converters.ocr_conv import fix_ocr_spacing, _join_ocr_items


def test_ibrohim_zayni_glued():
    assert fix_ocr_spacing("IbrohimZayni") == "Ibrohim Zayni"


def test_keeps_existing_space():
    assert fix_ocr_spacing("Ibrohim Zayni") == "Ibrohim Zayni"


def test_multiple_glued_names():
    assert fix_ocr_spacing("AliValiKarim") == "Ali Vali Karim"


def test_join_two_boxes_same_line():
    # Two boxes on same baseline with a gap
    items = [
        [[[10, 10], [80, 10], [80, 30], [10, 30]], "Ibrohim", 0.99],
        [[[90, 10], [150, 10], [150, 30], [90, 30]], "Zayni", 0.98],
    ]
    assert _join_ocr_items(items) == "Ibrohim Zayni"


def test_dense_two_lines_not_merged():
    # Line1: Ibrohim Zayni ; Line2: Yangi shahar  (y far apart)
    items = [
        [[[10, 10], [70, 10], [70, 28], [10, 28]], "Ibrohim", 0.99],
        [[[80, 10], [140, 10], [140, 28], [80, 28]], "Zayni", 0.98],
        [[[10, 50], [70, 50], [70, 68], [10, 68]], "Yangi", 0.97],
        [[[80, 50], [160, 50], [160, 68], [80, 68]], "shahar", 0.96],
    ]
    out = _join_ocr_items(items)
    assert "Ibrohim Zayni" in out
    assert "Yangi shahar" in out
    assert out.count("\n") >= 1


def test_uzbek_letters_in_camel():
    assert fix_ocr_spacing("şaharChiroy") == "şahar Chiroy"
