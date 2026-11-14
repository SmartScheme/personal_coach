"""Foydalanuvchi vaqt zonasi: tashqi qiymat tekshiriladi, 'bugun' va eslatmalar telefon zonasida."""
from types import SimpleNamespace

from app.core.config import settings
from app.core.timeutil import local_day_start_utc, local_tz, valid_tz


def test_valid_tz_accepts_only_real_iana_names():
    assert valid_tz("Asia/Kuala_Lumpur") == "Asia/Kuala_Lumpur"
    assert valid_tz("Asia/Tashkent") == "Asia/Tashkent"
    for bad in (None, "", "../../etc/passwd", "Mars/Base", "x" * 80):
        assert valid_tz(bad) is None


def test_local_tz_follows_user_then_falls_back_to_server():
    assert local_tz(SimpleNamespace(timezone="Asia/Kuala_Lumpur")).key == "Asia/Kuala_Lumpur"
    assert local_tz(SimpleNamespace(timezone=None)).key == settings.TIMEZONE
    assert local_tz(SimpleNamespace(timezone="garbage")).key == settings.TIMEZONE
    assert local_tz().key == settings.TIMEZONE


def test_day_start_differs_by_user_zone():
    kl = local_day_start_utc(SimpleNamespace(timezone="Asia/Kuala_Lumpur"))  # UTC+8: yarim tun UTC 16:00 da
    assert kl.hour == 16 and kl.minute == 0
    ny = local_day_start_utc(SimpleNamespace(timezone="America/New_York"))
    assert ny.hour in (4, 5)  # yozgi/qishki vaqt
