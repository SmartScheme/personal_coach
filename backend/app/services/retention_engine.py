from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from app.db.models import User

def update_daily_streak(user: User) -> Dict[str, Any]:
    """
    Foydalanuvchi har kuni ovqat yoki mashq kiritganda Duolingo uslubidagi
    'Streak' hisobini yangilaydi.
    """
    now = datetime.now(timezone.utc)
    today = now.date()

    if not user.streak_last_date:
        user.current_streak_days = 1
        user.longest_streak_days = max(user.longest_streak_days, 1)
        user.streak_last_date = now
        return {"streak": 1, "status": "started", "msg_uz": "🔥 1-kunlik oloving yoqildi!"}

    last_date = user.streak_last_date.date()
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


def detect_muscle_decay_alerts(user: User) -> List[str]:
    """
    Agar biror mushak guruhi 5 kundan ortiq mashq qilinmagan bo'lsa,
    foydalanuvchiga 'Mushaklar atrofiyaga uchrash xavfi' haqida signal beradi.
    """
    now = datetime.now(timezone.utc).date()
    alerts = []
    
    # Katta mushaklar: ko'krak, orqa (lats), oyoq (quads)
    monitored_muscles = {
        "chest": "Ko'krak mushaklaring",
        "lats": "Orqa qanotlaring (Lats)",
        "quads": "Oyoq mushaklaring (Quads)",
        "abs": "Qorin matbuoti (Press)"
    }

    last_dates = user.last_muscle_train_dates or {}

    for muscle_key, muscle_title in monitored_muscles.items():
        trained_at_str = last_dates.get(muscle_key)
        if not trained_at_str:
            continue

        trained_date = datetime.fromisoformat(trained_at_str).date()
        days_passed = (now - trained_date).days

        if days_passed >= 5:
            alerts.append(
                f"🚨 Diqqat! {muscle_title} oxirgi marta {days_passed} kun oldin ishlangan! "
                f"Mushak shakli va kuchi pasayishni boshlamoqda. Bugun hech bo'lmasa 20 daqiqa qon haydab qo'y!"
            )

    return alerts
