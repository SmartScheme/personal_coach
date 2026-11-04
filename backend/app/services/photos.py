"""Saqlanadigan rasmlar (profil va progress): kichraytiriladi, EXIF/GPS olib tashlanadi, faqat JPEG saqlanadi."""
from io import BytesIO

from PIL import Image, ImageOps

AVATAR_PX = 320
PROGRESS_PX = 1080


def normalize_jpeg(raw: bytes, max_px: int) -> bytes:
    with Image.open(BytesIO(raw)) as im:
        im = ImageOps.exif_transpose(im)  # telefon burilishini to'g'rilaymiz, keyin metadata tashlanadi
        im = im.convert("RGB")
        im.thumbnail((max_px, max_px))
        out = BytesIO()
        im.save(out, "JPEG", quality=85, optimize=True)  # exif berilmagani uchun yozilmaydi
        return out.getvalue()
