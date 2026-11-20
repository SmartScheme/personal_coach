from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from app.db.models import User
from app.core.timeutil import local_tz
from app.services.messages import msg

# Olov sovg'alari: shu kunga yetganda bir marta (umr bo'yi) PRO kunlar — kutilmagan mukofot odatni mustahkamlaydi
STREAK_GIFTS = {3: 1, 7: 2, 14: 3, 30: 7}


def _streak_gift(user: User, info: Dict[str, Any]) -> Dict[str, Any]:
    from app.services.billing import grant_pro  # lazy: aylana import oldini oladi

    n = info["streak"]
    if n not in STREAK_GIFTS or info["status"] == "already_active":
        return info
    prof = dict(user.ai_profile or {})
    got = list(prof.get("streak_gifts") or [])
    if n not in got:
        grant_pro(user, STREAK_GIFTS[n])
        prof["streak_gifts"] = got + [n]
        user.ai_profile = prof
        info["gift"] = STREAK_GIFTS[n]
    return info


def update_daily_streak(user: User) -> Dict[str, Any]:
    return _streak_gift(user, _update_streak(user))


def _update_streak(user: User) -> Dict[str, Any]:
    """
    Foydalanuvchi har kuni ovqat yoki mashq kiritganda Duolingo uslubidagi
    'Streak' hisobini yangilaydi.
    """
    now = datetime.now(timezone.utc)
    today = now.astimezone(local_tz(user)).date()

    if not user.streak_last_date:
        user.current_streak_days = 1
        user.longest_streak_days = max(user.longest_streak_days, 1)
        user.streak_last_date = now
        return {"streak": 1, "status": "started", "msg_uz": "🔥 1-kunlik oloving yoqildi!"}

    last_date = user.streak_last_date.astimezone(local_tz(user)).date()
    diff_days = (today - last_date).days

    if diff_days == 0:
        # Bugun allaqachon belgilangan
        return {"streak": user.current_streak_days, "status": "already_active", "msg_uz": f"🔥 {user.current_streak_days}-kunlik olov yonmoqda!"}
    elif diff_days == 1:
        # Ertasi kuni kirdi, streak davom etadi!
        user.current_streak_days += 1
        user.longest_streak_days = max(user.longest_streak_days, user.current_streak_days)
        user.streak_last_date = now
        return {"streak": user.current_streak_days, "status": "incremented", "msg_uz": f"🔥 Daxshat! {user.current_streak_days}-kunlik uzluksiz olov!"}
    elif diff_days == 2 and user.streak_freezes_left > 0:
        # 1 kun qoldirgan, lekin Streak Freeze bor
        user.streak_freezes_left -= 1
        user.current_streak_days += 1
        user.streak_last_date = now
        return {
            "streak": user.current_streak_days,
            "status": "freeze_saved",
            "msg_uz": f"🛡 'Streak Freeze' olovingni qutqarib qoldi! ({user.current_streak_days}-kun)"
        }
    else:
        # Streak uzildi
        user.current_streak_days = 1
        user.streak_last_date = now
        return {"streak": 1, "status": "reset", "msg_uz": "🔥 Yangi olov boshlandi! Bu safar rekordni yangilaymiz!"}


STREAK_KEYS = {"started": "streak_started", "already_active": "streak_active", "incremented": "streak_up", "freeze_saved": "streak_freeze", "reset": "streak_reset"}


def streak_state(user: User) -> Dict[str, Any]:
    """Ko'rsatish uchun olov holati: uzilgan (2+ kun, muzlatishsiz) olov 0 bo'lib ko'rinadi, today = bugun yoqilganmi."""
    tz = local_tz(user)
    if not user.streak_last_date:
        return {"days": 0, "today": False}
    gap = (datetime.now(tz).date() - user.streak_last_date.astimezone(tz).date()).days
    alive = gap <= 1 or (gap == 2 and (user.streak_freezes_left or 0) > 0)
    return {"days": user.current_streak_days if alive else 0, "today": gap == 0}


def streak_message(info: Dict[str, Any], lang: str = "uz") -> str:
    """update_daily_streak natijasini foydalanuvchi tilida matnga aylantiradi."""
    out = msg(STREAK_KEYS[info["status"]], lang, n=info["streak"])
    return out + ("\n" + msg("streak_gift", lang, n=info["streak"], d=info["gift"]) if info.get("gift") else "")


def detect_muscle_decay_alerts(user: User, lang: str = "uz") -> List[str]:
    """Katta mushak guruhi 5 kundan ortiq ishlanmagan bo'lsa, foydalanuvchi tilida ogohlantirish qaytaradi."""
    now = datetime.now(timezone.utc).date()
    alerts = []
    last_dates = user.last_muscle_train_dates or {}
    for muscle_key in ("chest", "lats", "quads", "abs"):
        trained_at_str = last_dates.get(muscle_key)
        if not trained_at_str:
            continue
        days_passed = (now - datetime.fromisoformat(trained_at_str).date()).days
        if days_passed >= 5:
            alerts.append(msg("decay", lang, muscle=msg(f"muscle_{muscle_key}", lang), days=days_passed))
    return alerts


async def notify_gift(user: User, info: Dict[str, Any]) -> None:
    """Ilovadan (API) olingan olov sovg'asi haqida botda ham xabar — sovg'a e'tibordan chetda qolmasin."""
    if not info.get("gift"):
        return
    from app.bot.bot_instance import bot

    try:
        await bot.send_message(user.tg_id, msg("streak_gift", user.lang, n=info["streak"], d=info["gift"]))
    except Exception:  # botni bloklagan bo'lsa ham sovg'a berilgan
        pass


async def revert_streak_if_idle(db, user: User) -> None:
    """Bugungi yagona yozuv o'chirilsa — olov ham qaytariladi (yozib-o'chirib olovni saqlab bo'lmasin)."""
    from sqlalchemy import func, select

    from app.core.timeutil import local_day_start_utc
    from app.db.models import MealLog, WorkoutSession

    tz = local_tz(user)
    if not user.streak_last_date or user.streak_last_date.astimezone(tz).date() != datetime.now(tz).date():
        return
    start = local_day_start_utc(user)
    meals = (await db.execute(select(func.count()).select_from(MealLog).where(MealLog.user_id == user.id, MealLog.logged_at >= start))).scalar_one()
    workouts = (await db.execute(select(func.count()).select_from(WorkoutSession).where(
        WorkoutSession.user_id == user.id, WorkoutSession.is_completed.is_(True), WorkoutSession.created_at >= start))).scalar_one()
    if meals or workouts:
        return
    user.current_streak_days = max(0, (user.current_streak_days or 0) - 1)
    # shortcut: kecha yoqilgan deb belgilanadi — oldingi aniq sana saqlanmaydi; olov uzilgan bo'lsa ham bir kunlik farq ko'rinmaydi
    user.streak_last_date = datetime.now(timezone.utc) - timedelta(days=1) if user.current_streak_days else None
