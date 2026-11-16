from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from app.db.models import User
from app.core.timeutil import local_tz
from app.services.messages import msg

def update_daily_streak(user: User) -> Dict[str, Any]:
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
    return msg(STREAK_KEYS[info["status"]], lang, n=info["streak"])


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
