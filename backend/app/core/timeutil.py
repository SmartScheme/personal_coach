from datetime import datetime, timezone
from functools import lru_cache
from typing import Optional
from zoneinfo import ZoneInfo, available_timezones

from app.core.config import settings


@lru_cache(maxsize=1)
def _known() -> frozenset:
    return frozenset(available_timezones())


def valid_tz(name: Optional[str]) -> Optional[str]:
    """Faqat haqiqiy IANA nomi (masalan Asia/Kuala_Lumpur) — tashqaridan kelgan qiymat tekshiriladi."""
    return name if name and len(name) <= 64 and name in _known() else None


def local_tz(user=None) -> ZoneInfo:
    """Foydalanuvchi telefonidagi vaqt zonasi (Mini App yuboradi); noma'lum bo'lsa server sozlamasi."""
    return ZoneInfo(valid_tz(getattr(user, "timezone", None)) or settings.TIMEZONE)


def local_day_start_utc(user=None) -> datetime:
    """Foydalanuvchi vaqt zonasidagi bugungi yarim tun (UTC da): 'bugun' hisoblari UTC emas, mahalliy kun bo'yicha."""
    now = datetime.now(local_tz(user))
    return now.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)


def local_month_start_utc(user=None) -> datetime:
    now = datetime.now(local_tz(user))
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
