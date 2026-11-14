"""Bepul foydalanuvchilar uchun AI limitlari (PRO — cheksiz). Hisob Redis'da: kunlik yoki oylik, mahalliy vaqt bo'yicha.
Redis ishlamasa foydalanuvchi bloklanmaydi (fail-open): limit — biznes qoidasi, xavfsizlik emas (spamni rate_limit to'xtatadi)."""
from datetime import datetime
from typing import Dict, Tuple

from app.core.config import settings
from app.core.deps import pro_active
from app.core.redis import get_redis
from app.core.timeutil import local_tz

# tur -> (davr, sozlamadagi limit nomi)
KINDS: Dict[str, Tuple[str, str]] = {
    "food_photo": ("day", "FREE_FOOD_PHOTOS_PER_DAY"),
    "chat": ("day", "FREE_CHAT_PER_DAY"),
    "scan": ("month", "FREE_SCANS_PER_MONTH"),
}

LIMIT_TEXT = {
    "food_photo": {"uz": "Bugungi bepul limit tugadi: kuniga {n} ta ovqat rasmi. PRO bilan cheksiz — ilovada Profil → PRO yoki /pro. Ovqatni matn bilan yozish bepul.",
                   "ru": "Бесплатный лимит на сегодня исчерпан: {n} фото еды в день. С PRO — без ограничений: Профиль → PRO в приложении или /pro. Ввод еды текстом бесплатный.",
                   "en": "Today's free limit is used up: {n} food photos a day. Unlimited with PRO — Profile → PRO in the app, or /pro. Typing meals as text is free."},
    "chat": {"uz": "Bugungi bepul limit tugadi: kuniga {n} ta murabbiy xabari. PRO bilan cheksiz — ilovada Profil → PRO yoki /pro. Ertaga yana yozishingiz mumkin.",
             "ru": "Бесплатный лимит на сегодня исчерпан: {n} сообщений тренеру в день. С PRO — без ограничений: Профиль → PRO в приложении или /pro. Завтра можно снова.",
             "en": "Today's free limit is used up: {n} coach messages a day. Unlimited with PRO — Profile → PRO in the app, or /pro. You can write again tomorrow."},
    "scan": {"uz": "Bu oyning bepul tana skani ishlatilgan (oyiga {n} ta). PRO bilan cheksiz — ilovada Profil → PRO yoki /pro.",
             "ru": "Бесплатный скан тела в этом месяце уже использован ({n} в месяц). С PRO — без ограничений: Профиль → PRO в приложении или /pro.",
             "en": "This month's free body scan is used ({n} a month). Unlimited with PRO — Profile → PRO in the app, or /pro."},
}


def limit_of(kind: str) -> int:
    return int(getattr(settings, KINDS[kind][1]))


def limit_text(kind: str, lang: str) -> str:
    texts = LIMIT_TEXT[kind]
    return texts.get(lang, texts["uz"]).format(n=limit_of(kind))


def _key(kind: str, user_id: int, tz=None) -> Tuple[str, int]:
    now = datetime.now(tz or local_tz())
    if KINDS[kind][0] == "day":
        return f"free:{kind}:{user_id}:{now:%Y%m%d}", 2 * 86400
    return f"free:{kind}:{user_id}:{now:%Y%m}", 32 * 86400


async def consume_free(user, kind: str) -> bool:
    """True — ruxsat (PRO yoki limit ichida, hisoblandi). False — bugungi/shu oyning bepul limiti tugagan."""
    if pro_active(user):
        return True
    key, ttl = _key(kind, user.id, local_tz(user))
    try:
        r = get_redis()
        used = await r.incr(key)
        if used == 1:
            await r.expire(key, ttl)
        if used > limit_of(kind):
            await r.decr(key)  # rad etilgan urinish hisobni oshirmasin
            return False
    except Exception:
        return True
    return True


async def refund_free(user, kind: str) -> None:
    """AI xato bersa — hisobni qaytaramiz (muvaffaqiyatsiz urinish uchun limit yo'qolmasin)."""
    if pro_active(user):
        return
    try:
        await get_redis().decr(_key(kind, user.id, local_tz(user))[0])
    except Exception:
        pass


async def usage(user) -> Dict[str, Dict[str, int]]:
    out = {}
    for kind in KINDS:
        try:
            used = int(await get_redis().get(_key(kind, user.id, local_tz(user))[0]) or 0)
        except Exception:
            used = 0
        out[kind] = {"used": used, "limit": limit_of(kind)}
    return out
