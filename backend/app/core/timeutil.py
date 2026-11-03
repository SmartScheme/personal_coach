from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.core.config import settings


def local_tz() -> ZoneInfo:
    return ZoneInfo(settings.TIMEZONE)


def local_day_start_utc() -> datetime:
    """Foydalanuvchi vaqt zonasidagi bugungi yarim tun (UTC da): 'bugun' hisoblari UTC emas, mahalliy kun bo'yicha."""
    now = datetime.now(local_tz())
    return now.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)


def local_month_start_utc() -> datetime:
    now = datetime.now(local_tz())
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
