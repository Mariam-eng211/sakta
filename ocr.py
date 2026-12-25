"""Turns a screenshot into text with Tesseract (Russian + Kyrgyz + English)."""

import io

import pytesseract
from PIL import Image, ImageOps, ImageStat

OCR_LANGS = "rus+kir+eng"


def prepare(img: Image.Image) -> Image.Image:
    img = ImageOps.exif_transpose(img).convert("L")  # grayscale
    # Dark mode screenshots: light text on dark background -> invert.
    if ImageStat.Stat(img).mean[0] < 110:
        img = ImageOps.invert(img)
    # Small screenshots read badly: upscale.
    if img.width < 1200:
        scale = 1200 / img.width
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
    return img


def image_to_text(data: bytes) -> str:
    img = prepare(Image.open(io.BytesIO(data)))
    text = pytesseract.image_to_string(img, lang=OCR_LANGS)
    return " ".join(text.split())
