"""Zal vaqti eslatmasi, trial'dan keyingi 24 soatlik narx va asoschi fikr so'rovi — sof mantiq."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.bot.handlers.feedback import TEXT, is_feedback_reply
from app.core.config import settings
from app.services.billing import offer_until, price_uzs, start_offer
from app.services.scheduler import train_due


def test_train_due_one_hour_before_on_schedule_days():
    mon_17 = datetime(2026, 11, 16, 17, 0)  # dushanba (0)
    assert train_due("18:00", [0, 2, 4], mon_17)
    assert not train_due("18:00", [1, 3], mon_17)  # bugun dam kuni
    assert not train_due("19:00", [0], mon_17)
    assert train_due("18:00", None, mon_17)  # jadval yo'q — har kuni
    sun_23 = datetime(2026, 11, 15, 23, 30)  # yakshanba 23:30 -> dushanba 00:30 mashqi
    assert train_due("00:30", [0], sun_23)


def test_offer_price_only_within_24h():
    u = SimpleNamespace(ai_profile={})
    assert price_uzs(u) == settings.PRO_PRICE_UZS and offer_until(u) is None
    start_offer(u)
    assert price_uzs(u) == settings.OFFER_PRICE_UZS and offer_until(u) is not None
    u.ai_profile["offer_until"] = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    assert price_uzs(u) == settings.PRO_PRICE_UZS
    u.ai_profile["offer_until"] = "garbage"
    assert price_uzs(u) == settings.PRO_PRICE_UZS


def test_feedback_reply_detected_only_for_founder_message():
    bot = SimpleNamespace(is_bot=True)
    founder = SimpleNamespace(from_user=bot, text=TEXT["uz"])
    other = SimpleNamespace(from_user=bot, text="Tushlik vaqti!")
    assert is_feedback_reply(SimpleNamespace(reply_to_message=founder, text="Juda zo'r, lekin uy mashqlari kam"))
    assert not is_feedback_reply(SimpleNamespace(reply_to_message=other, text="salom"))
    assert not is_feedback_reply(SimpleNamespace(reply_to_message=None, text="salom"))


def test_evening_report_gives_one_concrete_tip():
    from datetime import date
    from zoneinfo import ZoneInfo

    from app.services.scheduler import evening_report

    tz = ZoneInfo("Asia/Tashkent")
    u = SimpleNamespace(lang="uz", streak_last_date=None, current_streak_days=0, target_kcal=2500, target_protein_g=150)
    assert "ovqat yozilmadi" in evening_report(u, 0, 0, 0, date(2026, 11, 15), tz)
    low = evening_report(u, 1400, 60, 3, date(2026, 11, 15), tz)
    assert "1400 / 2500" in low and "tvorog" in low
    over = evening_report(u, 3200, 160, 4, date(2026, 11, 15), tz)
    assert "700 kkal ko'p" in over
    ok = evening_report(u, 2450, 145, 4, date(2026, 11, 15), tz)
    assert "Zo'r kun" in ok
