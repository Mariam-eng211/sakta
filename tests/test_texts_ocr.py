import io

from PIL import Image, ImageDraw, ImageFont

import ocr
from texts import REASONS, TEXTS


def test_all_languages_have_same_keys():
    assert TEXTS["ru"].keys() == TEXTS["ky"].keys() == TEXTS["en"].keys()
    for r in REASONS.values():
        assert set(r) == {"ru", "ky", "en"}


def test_no_text_calls_anything_safe():
    for lang in TEXTS.values():
        for text in lang.values():
            assert "безопасно" not in text.lower() and "коопсуз" not in text.lower()


def _screenshot(dark: bool) -> bytes:
    img = Image.new("RGB", (900, 200), "black" if dark else "white")
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
    ImageDraw.Draw(img).text((20, 70), "Ваша карта заблокирована", fill="white" if dark else "black", font=font)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def test_ocr_light_and_dark_mode():
    for dark in (False, True):
        text = ocr.image_to_text(_screenshot(dark)).lower()
        assert "карта" in text and "заблокирована" in text, text
