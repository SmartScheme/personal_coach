"""Inline rejim — viral halqa: istalgan chatda "@ironform_ai_bot osh 300g" → kaloriya kartasi.
Ovqat javobidagi "📤 Do'stga ko'rsatish" tugmasi ham shu yerga keladi ("#<meal_id>" — o'z yozuvi, rasm bilan).
Har karta ostida yuboruvchining taklif havolasi: do'sti kirib sozlashni tugatsa — ikkalasiga +3 kun PRO."""
import hashlib
import html
import json
import logging
import re
from typing import Optional

from aiogram import Router
from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup, InlineQuery, InlineQueryResultArticle, InlineQueryResultCachedPhoto,
    InlineQueryResultsButton, InputTextMessageContent,
)
from sqlalchemy import select

from app.core.config import settings
from app.core.database import async_session_maker
from app.core.ratelimit import allowed
from app.core.redis import get_redis
from app.db.models import MealLog, User
from app.services import referral

log = logging.getLogger(__name__)
router = Router()

_OWN = re.compile(r"^#(\d{1,10})$")

TEXT = {
    "card": {
        "uz": "🍽 <b>{name}</b>\n🔥 <b>{kcal} kkal</b> · 🥩 {p} g oqsil · 🍞 {c} g uglevod · 🥑 {f} g yog'\n\n🤖 <i>Iron Form AI hisobladi — ovqatni rasmga oling yoki yozing, kaloriyasini aytadi.</i>",
        "ru": "🍽 <b>{name}</b>\n🔥 <b>{kcal} ккал</b> · 🥩 {p} г белка · 🍞 {c} г углеводов · 🥑 {f} г жиров\n\n🤖 <i>Посчитал Iron Form AI — сфоткай или напиши еду, он скажет калории.</i>",
        "en": "🍽 <b>{name}</b>\n🔥 <b>{kcal} kcal</b> · 🥩 {p} g protein · 🍞 {c} g carbs · 🥑 {f} g fat\n\n🤖 <i>Counted by Iron Form AI — snap or type your food, it tells the calories.</i>",
    },
    "cta": {"uz": "🔥 Menikini ham hisobla", "ru": "🔥 Посчитать и моё", "en": "🔥 Count mine too"},
    "hint_title": {"uz": "Taom nomini yozing — kaloriyasini aytaman", "ru": "Напишите блюдо — скажу калории", "en": "Type a dish — I'll tell the calories"},
    "hint_desc": {"uz": "masalan: osh 300g · 2 ta somsa · coca-cola 0.5", "ru": "например: плов 300г · 2 самсы · кола 0.5", "en": "e.g. plov 300g · 2 samsa · coke 0.5"},
    "invite": {
        "uz": "💪 Men Iron Form AI bilan ovqat kaloriyasini hisoblayman — rasmga olasan, o'zi aytadi. Sen ham sinab ko'r (1 hafta PRO bepul + do'stdan +3 kun):",
        "ru": "💪 Считаю калории с Iron Form AI — сфоткал, и он сам говорит. Попробуй и ты (неделя PRO бесплатно + 3 дня от друга):",
        "en": "💪 I count calories with Iron Form AI — snap a photo and it tells you. Try it (1 week PRO free + 3 days from a friend):",
    },
    "unknown": {"uz": "Botda hisoblash (rasm ham bo'ladi)", "ru": "Посчитать в боте (можно фото)", "en": "Count in the bot (photo works too)"},
    "share": {"uz": "📤 Do'stga ko'rsatish", "ru": "📤 Показать другу", "en": "📤 Show a friend"},
}


def tx(key: str, lang: str, **kw) -> str:
    t = TEXT[key]
    return (t.get(lang) or t["uz"]).format(**kw)


_inline = {"on": False, "at": 0.0}


async def inline_on() -> bool:
    """BotFather'da inline yoqilganmi (10 daqiqa keshlanadi): o'chiq bo'lsa tugma ko'rsatilmaydi — bosilsa bo'sh qolardi."""
    import time

    from app.bot.bot_instance import bot

    if time.monotonic() - _inline["at"] > 600:
        try:
            _inline["on"] = bool((await bot.get_me()).supports_inline_queries)
        except Exception:
            log.warning("get_me failed", exc_info=True)
        _inline["at"] = time.monotonic()
    return _inline["on"]


def share_button(lang: str, meal_id: int) -> InlineKeyboardButton:
    """Ovqat javobi ostidagi tugma: chat tanlanadi, karta (rasm bilan bo'lsa — rasm) yuboriladi."""
    return InlineKeyboardButton(text=tx("share", lang), switch_inline_query=f"#{meal_id}")


async def share_row(lang: str, meal_id: int) -> list:
    return [share_button(lang, meal_id)] if await inline_on() else []


def card(lang: str, name: str, kcal, p, c, f) -> str:
    return tx("card", lang, name=html.escape(name[:80]), kcal=round(kcal), p=round(p), c=round(c), f=round(f))


async def remember_photo(meal_id: int, file_id: str) -> None:
    try:
        await get_redis().set(f"mealphoto:{meal_id}", file_id, ex=30 * 86400)
    except Exception:
        log.warning("mealphoto save failed", exc_info=True)


async def _estimate(query: str, lang: str, tg_id: int) -> Optional[dict]:
    """Avval mahalliy baza (bepul, aniq), keyin AI — keshlanadi va cheklanadi (inline har harf terilganda keladi)."""
    from app.services.ai_vision import analyze_food_dish
    from app.services.local_food import local_food_result

    key = f"inl:{lang}:{hashlib.sha1(query.lower().encode()).hexdigest()}"
    r = get_redis()
    try:
        if cached := await r.get(key):
            return json.loads(cached)
    except Exception:
        pass
    food = local_food_result(query, lang, strict=True)
    if not food:
        if not await allowed("inline_ai", tg_id, 20, 3600):
            return None
        try:
            food = await analyze_food_dish(text_or_voice_input=query, lang=lang)
        except Exception:
            log.info("inline food not recognized", exc_info=True)
            return None
    if not food or not food.is_food or food.calories <= 0:
        return None
    res = {"name": food.dish_name, "kcal": food.calories, "p": food.protein_g, "c": food.carbs_g, "f": food.fats_g}
    try:
        await r.set(key, json.dumps(res), ex=7 * 86400)
    except Exception:
        pass
    return res


@router.inline_query()
async def inline_food(q: InlineQuery):
    query = q.query.strip()[:120]
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == q.from_user.id))).scalar_one_or_none()
        own = _OWN.match(query)
        meal = await session.get(MealLog, int(own.group(1))) if own and user else None
    lc = q.from_user.language_code or ""
    lang = user.lang if user else ("ru" if lc.startswith("ru") else "en" if lc.startswith("en") else "uz")
    link = referral.link_for(user) if user else f"https://t.me/{settings.BOT_USERNAME}"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=tx("cta", lang), url=link)]])
    open_bot = InlineQueryResultsButton(text=tx("unknown", lang), start_parameter="inline")

    if meal and meal.user_id == user.id:  # o'z yozuvi: aniq yozilgan raqamlar, rasm bo'lsa rasm bilan
        text = card(lang, meal.dish_name, meal.kcal, meal.protein_g, meal.carbs_g, meal.fats_g)
        try:
            photo = await get_redis().get(f"mealphoto:{meal.id}")
        except Exception:
            photo = None
        if photo:
            res = InlineQueryResultCachedPhoto(id=f"m{meal.id}", photo_file_id=photo if isinstance(photo, str) else photo.decode(),
                                               caption=text, parse_mode="HTML", reply_markup=kb)
        else:
            res = InlineQueryResultArticle(id=f"m{meal.id}", title=f"🍽 {meal.dish_name[:60]} — {round(meal.kcal)} kkal",
                                           input_message_content=InputTextMessageContent(message_text=text, parse_mode="HTML"), reply_markup=kb)
        await q.answer([res], cache_time=0, is_personal=True)
        return

    if len(query) < 3 or own:
        hint = InlineQueryResultArticle(
            id="hint", title=tx("hint_title", lang), description=tx("hint_desc", lang),
            input_message_content=InputTextMessageContent(message_text=f"{tx('invite', lang)}\n{link}"), reply_markup=kb)
        await q.answer([hint], cache_time=0, is_personal=True)
        return

    food = await _estimate(query, lang, q.from_user.id)
    if not food:
        await q.answer([], cache_time=5, is_personal=True, button=open_bot)
        return
    text = card(lang, food["name"], food["kcal"], food["p"], food["c"], food["f"])
    res = InlineQueryResultArticle(
        id=hashlib.sha1(query.lower().encode()).hexdigest()[:32],
        title=f"🔥 {round(food['kcal'])} kkal — {food['name'][:50]}",
        description=f"🥩 {round(food['p'])} g · 🍞 {round(food['c'])} g · 🥑 {round(food['f'])} g",
        input_message_content=InputTextMessageContent(message_text=text, parse_mode="HTML"), reply_markup=kb)
    await q.answer([res], cache_time=300, is_personal=True, button=open_bot)
