import html
import json
import logging
import re

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select

from app.bot.keyboards import get_webapp_keyboard
from app.core.database import async_session_maker
from app.core.ratelimit import allowed
from app.core.redis import get_redis
from app.db.models import AthleteTier, Exercise, MealLog, User
from app.services import referral
from app.services.billing import start_trial
from app.services.limits import consume_free, limit_text, refund_free
from app.services.messages import msg
from app.services.plan import apply_plan_change
from app.services.programs import program_for
from app.services.ai_coach import process_coach_conversation
from app.services.ai_goal import apply_goal, infer_goal
from app.services.nutrition_targets import GOAL_ADJUST, apply_targets, compute_targets

log = logging.getLogger(__name__)
router = Router()

STEPS = ["goal", "tier", "equipment", "injury", "sex"]  # keyin matnli "stats" qadami

OPT = {
    "uz": {
        "goal": [("fat_loss", "🔥 Sushka (yog' yoqish)"), ("recomp", "⚖️ Recomp (yog' ↓, mushak ↑)"), ("muscle_gain", "💪 Massa"), ("strength", "🏋️ Kuch")],
        "tier": [("rookie", "🌱 Yangi (0–6 oy)"), ("warrior", "⚔️ O'rta (6–24 oy)"), ("titan", "🗿 Titan (2+ yil)")],
        "equipment": [("full_gym", "🏢 To'liq zal"), ("dumbbells_only", "🏠 Faqat gantel"), ("home_calisthenics", "🤸 Uyda, o'z vazn")],
        "injury": [("none", "✅ Jarohat yo'q"), ("spine", "⚠️ Bel/umurtqa muammosi")],
        "sex": [("male", "👨 Erkak"), ("female", "👩 Ayol")],
    },
    "ru": {
        "goal": [("fat_loss", "🔥 Сушка"), ("recomp", "⚖️ Рекомпозиция"), ("muscle_gain", "💪 Масса"), ("strength", "🏋️ Сила")],
        "tier": [("rookie", "🌱 Новичок (0–6 мес)"), ("warrior", "⚔️ Средний (6–24 мес)"), ("titan", "🗿 Титан (2+ года)")],
        "equipment": [("full_gym", "🏢 Полный зал"), ("dumbbells_only", "🏠 Только гантели"), ("home_calisthenics", "🤸 Дома, свой вес")],
        "injury": [("none", "✅ Травм нет"), ("spine", "⚠️ Проблемы со спиной")],
        "sex": [("male", "👨 Мужчина"), ("female", "👩 Женщина")],
    },
    "en": {
        "goal": [("fat_loss", "🔥 Cut (lose fat)"), ("recomp", "⚖️ Recomp"), ("muscle_gain", "💪 Mass"), ("strength", "🏋️ Strength")],
        "tier": [("rookie", "🌱 Beginner (0–6 mo)"), ("warrior", "⚔️ Intermediate (6–24 mo)"), ("titan", "🗿 Titan (2+ yrs)")],
        "equipment": [("full_gym", "🏢 Full gym"), ("dumbbells_only", "🏠 Dumbbells only"), ("home_calisthenics", "🤸 Home, bodyweight")],
        "injury": [("none", "✅ No injuries"), ("spine", "⚠️ Back / spine issues")],
        "sex": [("male", "👨 Male"), ("female", "👩 Female")],
    },
}

TXT = {
    "uz": {
        "goal": "<b>🎯 3-QADAM: Asosiy maqsading?</b>",
        "tier": "<b>🏋️ Zaldagi tajribang?</b>\nShunga qarab mashqlar sonini sozlayman.",
        "equipment": "<b>🛠 Qayerda shug'ullanasan?</b>",
        "injury": "<b>🩹 Bel yoki umurtqada muammo bormi?</b>\nBo'lsa, og'ir stanoviya/skvat kabi mashqlarni rejadan chiqaraman.",
        "sex": "<b>👤 Jinsing?</b> (kaloriyani to'g'ri hisoblash uchun)",
        "stats": "<b>📏 Oxirgi qadam!</b>\nBo'y (sm), vazn (kg) va yoshingni bitta xabarda yoz.\nMasalan: <code>180 85 25</code>",
        "bad_stats": "Tushunmadim 🤔 Uchta raqamni yoz: bo'y, vazn, yosh. Masalan: <code>180 85 25</code>",
        "done": "🎉 <b>PROTOKOLING TAYYOR!</b>\n\n🔥 Kaloriya: <b>{kcal}</b> kkal\n🥩 Oqsil: <b>{p}</b> g • 🍞 Uglevod: <b>{c}</b> g • 🥑 Yog': <b>{f}</b> g\n\n👉 <b>Birinchi qadam — hozir:</b> bugun nima yeganingizni shu yerga yozing yoki ovoz bilan ayting (masalan: «osh va salat», «2 ta tuxum va non»). Kaloriyangizni darhol hisoblab beraman.\n\nZal rejasi va qolgan hammasi Mini App'da 👇",
        "finish": "Avval tez sozlashni tugatamiz — tugmalardan birini tanla 👆",
        "ai_off": "Murabbiy-AI hozir band. Birozdan keyin yana urinib ko'r. Mashq va ovqat esa Mini App'da ishlayapti: /app",
        "skip": "⏭ Skanersiz davom etish",
        "slow_down": "Sekinroq 🙂 Bir daqiqadan keyin yana yozing.",
        "help": "<b>Buyruqlar</b>\n/app — Mini App'ni ochish (mashq, ovqat, reyting va battle)\n/pro — PRO obuna\n/scan — yangi tana skani\n/invite — do'st taklif qilish (+3 kun PRO)\n/jamoa — jamoa guruhi (+5 kun PRO)\n\n🍽 Ovqatni yozing yoki ovoz bilan ayting: «osh yedim», «300ml sut, 2 ta tuxum» — hisoblab, yozib qo'yaman\n📸 Ovqat rasmini yuboring — KBJU hisoblayman\n💬 Har qanday savol — murabbiyga",
    },
    "ru": {
        "goal": "<b>🎯 ШАГ 3: Главная цель?</b>",
        "tier": "<b>🏋️ Опыт в зале?</b>\nПодстрою количество упражнений.",
        "equipment": "<b>🛠 Где занимаешься?</b>",
        "injury": "<b>🩹 Есть проблемы со спиной?</b>\nЕсли да — уберу тяжёлую становую/присед из плана.",
        "sex": "<b>👤 Пол?</b> (для точного расчёта калорий)",
        "stats": "<b>📏 Последний шаг!</b>\nНапиши рост (см), вес (кг) и возраст одним сообщением.\nНапример: <code>180 85 25</code>",
        "bad_stats": "Не понял 🤔 Напиши три числа: рост, вес, возраст. Например: <code>180 85 25</code>",
        "done": "🎉 <b>ПРОТОКОЛ ГОТОВ!</b>\n\n🔥 Калории: <b>{kcal}</b> ккал\n🥩 Белок: <b>{p}</b> г • 🍞 Углеводы: <b>{c}</b> г • 🥑 Жиры: <b>{f}</b> г\n\n👉 <b>Первый шаг — прямо сейчас:</b> напишите или скажите голосом, что вы сегодня ели (например: «плов и салат», «2 яйца и хлеб»). Сразу посчитаю калории.\n\nПлан тренировок и всё остальное — в Mini App 👇",
        "finish": "Сначала закончим настройку — выбери вариант выше 👆",
        "ai_off": "AI-тренер сейчас занят. Попробуй позже. Тренировки и еда работают в Mini App: /app",
        "skip": "⏭ Продолжить без скана",
        "slow_down": "Помедленнее 🙂 Напиши снова через минуту.",
        "help": "<b>Команды</b>\n/app — открыть Mini App (тренировки, еда, рейтинг и батл)\n/pro — PRO подписка\n/scan — новый скан тела\n/invite — пригласить друга (+3 дня PRO)\n/jamoa — группа сообщества (+5 дней PRO)\n\n🍽 Напишите или скажите голосом, что съели: «ел плов», «300мл молока, 2 яйца» — посчитаю и запишу\n📸 Фото еды — посчитаю КБЖУ\n💬 Любой вопрос — тренеру",
    },
    "en": {
        "goal": "<b>🎯 STEP 3: Your main goal?</b>",
        "tier": "<b>🏋️ Gym experience?</b>\nI'll scale the number of exercises to it.",
        "equipment": "<b>🛠 Where do you train?</b>",
        "injury": "<b>🩹 Any back or spine issues?</b>\nIf so, I'll remove heavy deadlifts/squats from your plan.",
        "sex": "<b>👤 Sex?</b> (for accurate calorie math)",
        "stats": "<b>📏 Last step!</b>\nSend height (cm), weight (kg) and age in one message.\nExample: <code>180 85 25</code>",
        "bad_stats": "Didn't get that 🤔 Send three numbers: height, weight, age. Example: <code>180 85 25</code>",
        "done": "🎉 <b>YOUR PROTOCOL IS READY!</b>\n\n🔥 Calories: <b>{kcal}</b> kcal\n🥩 Protein: <b>{p}</b> g • 🍞 Carbs: <b>{c}</b> g • 🥑 Fats: <b>{f}</b> g\n\n👉 <b>First step — right now:</b> type or say by voice what you ate today (e.g. «plov and salad», «2 eggs and bread»). I'll count your calories instantly.\n\nYour gym plan and everything else is in the Mini App 👇",
        "finish": "Let's finish the quick setup first — pick an option above 👆",
        "ai_off": "The AI coach is busy right now. Try again later. Workouts and food tracking work in the Mini App: /app",
        "skip": "⏭ Continue without scan",
        "slow_down": "Slow down 🙂 Try again in a minute.",
        "help": "<b>Commands</b>\n/app — open the Mini App (workouts, food, ranking & battles)\n/pro — PRO subscription\n/scan — new body scan\n/invite — invite a friend (+3 days PRO)\n/jamoa — community group (+5 days PRO)\n\n🍽 Type or say what you ate: «had plov», «300ml milk, 2 eggs» — I'll count and log it\n📸 Send a food photo — I'll count macros\n💬 Any question — to your coach",
    },
}


def t(lang: str, key: str) -> str:
    return TXT.get(lang, TXT["uz"])[key]


def _keyboard(lang: str, step: str) -> InlineKeyboardMarkup:
    options = OPT.get(lang, OPT["uz"])[step]
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=label, callback_data=f"ob:{step}:{value}")] for value, label in options]
    )


def skip_scan_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t(lang, "skip"), callback_data="ob:skipscan:1")]])


async def begin_questionnaire(message: Message, tg_id: int, lang: str) -> None:
    """Skan tugagach (yoki o'tkazib yuborilgach) tugmali savollarni boshlaydi."""
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == tg_id))).scalar_one_or_none()
        if not user:
            return
        user.ai_profile = {**(user.ai_profile or {}), "step": "goal"}
        await session.commit()
    await message.answer(t(lang, "goal"), reply_markup=_keyboard(lang, "goal"))


@router.callback_query(F.data.startswith("ob:"))
async def handle_step(callback: CallbackQuery):
    _, step, value = callback.data.split(":", 2)
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == callback.from_user.id))).scalar_one_or_none()
        if not user:
            await callback.answer()
            return
        lang = user.lang
        profile = dict(user.ai_profile or {})

        if step == "skipscan":
            if user.is_onboarded or profile.get("step"):  # eskirgan tugma
                await callback.answer()
                return
            profile["step"] = "goal"
            next_step = "goal"
        elif step in STEPS and profile.get("step") == step and value in {v for v, _ in OPT["uz"][step]}:
            if step == "tier":
                user.athlete_tier = AthleteTier(value)
            profile[step] = value
            idx = STEPS.index(step) + 1
            next_step = STEPS[idx] if idx < len(STEPS) else "stats"
            profile["step"] = next_step
        else:
            await callback.answer()
            return
        user.ai_profile = profile
        await session.commit()

    markup = _keyboard(lang, next_step) if next_step in STEPS else None
    await callback.answer()
    try:
        await callback.message.edit_text(t(lang, next_step), reply_markup=markup)
    except TelegramBadRequest:  # ikki marta bosish: 'message is not modified'
        pass


def parse_stats(text: str):
    nums = re.findall(r"\d+(?:[.,]\d+)?", text)
    if len(nums) != 3:
        return None
    h, w, a = (float(n.replace(",", ".")) for n in nums)
    if not (120 <= h <= 230 and 30 <= w <= 250 and 12 <= a <= 80):
        return None
    return h, w, int(a)


CHANGED = {
    "uz": {"goal": "maqsad", "tier": "daraja", "equipment": "jihoz", "injury": "jarohat", "schedule": "mashq kunlari", "exercises": "mashqlar", "weight_kg": "vazn", "split": "mashq bo'linishi"},
    "ru": {"goal": "цель", "tier": "уровень", "equipment": "инвентарь", "injury": "травма", "schedule": "дни тренировок", "exercises": "упражнения", "weight_kg": "вес", "split": "сплит"},
    "en": {"goal": "goal", "tier": "level", "equipment": "equipment", "injury": "injury", "schedule": "training days", "exercises": "exercises", "weight_kg": "weight", "split": "split"},
}
UPDATED = {"uz": "✅ Reja yangilandi", "ru": "✅ План обновлён", "en": "✅ Plan updated"}


async def coach_reply(user: User, text: str, session=None, count_free: bool = True) -> str:
    """Erkin savol-javob: AI murabbiy, oxirgi 10 ta xabar Redis'da. session berilsa — murabbiy rejani ham o'zgartira oladi."""
    if not await allowed("coach", user.tg_id, 15, 60):
        return t(user.lang, "slow_down")
    if count_free and not await consume_free(user, "chat"):
        return limit_text("chat", user.lang)
    key = f"coach:{user.tg_id}"
    try:
        r = get_redis()
        history = [json.loads(x) for x in await r.lrange(key, -10, -1)]
    except Exception:
        r, history = None, []
    history.append({"role": "user", "content": text})
    p = user.ai_profile or {}
    catalog, ids = "", []
    if session is not None:
        rows = (await session.execute(select(Exercise.id, Exercise.name_en))).all()
        ids = [i for i, _ in rows]
        catalog = "\nEXERCISE CATALOG (id: name): " + "; ".join(f"{i}: {n}" for i, n in rows)
    program = program_for(user.archetype_id, p)
    summary = (
        f"Onboarding is COMPLETE: answer the user's questions directly as their coach, do not run an intake. "
        f"Goal: {p.get('goal')}, level: {user.athlete_tier.value}, equipment: {p.get('equipment')}, "
        f"injury: {p.get('injury')}, weight: {user.weight_kg} kg, training weekdays: {p.get('schedule')}, "
        f"removed exercises: {p.get('avoid_exercises') or []}, program: {program.style} ({', '.join(d.name for d in program.days)}), "
        f"targets: {user.target_kcal} kcal / {user.target_protein_g} g protein, hero match: {user.hero_match_pct}%."
        + catalog
    )
    try:
        resp = await process_coach_conversation(user.lang, summary, user.archetype_id or "Champion", history)
    except Exception:
        log.exception("coach chat failed")
        await refund_free(user, "chat")  # API'da ham hisoblangan bo'lsa, xato uchun limit yo'qolmasin
        return t(user.lang, "ai_off")
    if resp is None or not resp.reply_message:  # model rad etsa/bo'sh qaytarsa — bot jim qolmasin (oldin 500 bo'lardi)
        log.warning("coach returned empty reply for %s", user.tg_id)
        await refund_free(user, "chat")
        return t(user.lang, "ai_off")
    reply = resp.reply_message
    if session is not None and resp.plan_change is not None:
        changed = apply_plan_change(user, resp.plan_change, ids)
        if changed:
            await session.commit()
            labels = CHANGED.get(user.lang, CHANGED["uz"])
            reply += f"\n\n{UPDATED.get(user.lang, UPDATED['uz'])}: {', '.join(labels[c] for c in changed)}"
    if r:
        try:
            await r.rpush(key, json.dumps({"role": "user", "content": text}), json.dumps({"role": "assistant", "content": reply}))
            await r.ltrim(key, -20, -1)
            await r.expire(key, 7 * 24 * 3600)
        except Exception:
            pass
    return reply


# "osh yedim", "nonushtaga 2 ta tuxum" — ovqat yeganini aytgan xabar (savol emas)
_ATE = re.compile(r"(?<!\w)(?:ye(?:d[iu]?[mk]|di|yapman|ganman|b\s?oldim)|ich(?:d[iu]?m|yapman)|съел|поел|выпил)(?!\w)|(?<!\w)(?:nonushta|tushlik|kechki\s+ovqat|завтрак|обед|ужин|i\s+ate|had\s+(?:breakfast|lunch|dinner))", re.I)
# "300ml sut", "2 dona lavlagi", "150gr sabzi" — miqdor + ovqat so'zi bo'lsa, "yedim" yozilmagan bo'lsa ham ovqat ro'yxati
_QTY = re.compile(r"\d+(?:[.,]\d+)?\s*(?:g|gr|gramm?|kg|ml|l|litr|dona|ta|qoshiq|qoşiq|osh\s*qoshiq|stakan|piyola|kosa|tilim|bo'lak|г|гр|кг|мл|л|шт|ложк\w*|стакан\w*)(?!\w)", re.I)
_FOODISH = re.compile(r"(?<!\w)(?:sut|non|go'sht|gosht|tovuq|guruch|osh|palov|salat|tuxum|qatiq|tvorog|protein|sabzi|kartoshka|makaron|baliq|olma|banan|yong'oq|choy|qahva|sho'rva|shorva|somsa|lag'mon|manti|lavlagi|pishloq|asal|bo'tqa|botqa|yorma|kasha|молок\w*|хлеб|мяс\w*|куриц\w*|рис|яйц\w*|салат|творог|протеин|каш\w*|рыб\w*|milk|bread|meat|chicken|rice|egg\w*|salad|oats|fish)", re.I)
_MEALTIME = re.compile(r"(?<!\w)(?:ertalab|nonushta|tushlik\w*|kechki|kechqurun|kechasi|peshin\w*|завтрак\w*|обед\w*|ужин\w*|утром|вечером|breakfast|lunch|dinner)(?!\w)", re.I)
MEAL_SUMMARY = {
    "uz": "ℹ️ Bugun oldin ham ovqat yozilgan edi. Bu butun kunlik ro'yxat bo'lsa — «🔁 Bugungilar o'rniga» ni bosing, ikki marta hisoblanmasin.",
    "ru": "ℹ️ Сегодня уже были записи. Если это список за весь день — нажмите «🔁 Вместо сегодняшних», чтобы не считать дважды.",
    "en": "ℹ️ You already logged meals today. If this is the whole day — tap «🔁 Replace today's», so nothing counts twice.",
}
MEAL_BTN = {"uz": ("↩️ Bekor qilish", "🔁 Bugungilar o'rniga"), "ru": ("↩️ Отменить", "🔁 Вместо сегодняшних"), "en": ("↩️ Undo", "🔁 Replace today's")}
MEAL_UNDONE = {"uz": "↩️ O'chirildi. Bugun jami: {day} kkal.", "ru": "↩️ Удалено. Сегодня всего: {day} ккал.", "en": "↩️ Removed. Today total: {day} kcal."}
MEAL_REPLACED = {"uz": "🔁 Bugungi oldingi {n} ta yozuv o'chirildi. Bugun jami: {day} kkal.", "ru": "🔁 Удалено прежних записей: {n}. Сегодня всего: {day} ккал.", "en": "🔁 Removed {n} earlier entries. Today total: {day} kcal."}
_ASK = re.compile(r"(?<!\w)(?:qancha|necha|nechta|bormi|mumkinmi|сколько|можно|how\s+much|how\s+many)(?!\w)", re.I)
MEAL_OK = {
    "uz": "✅ Yozib qo'ydim: <b>{name}</b> — ~{kcal} kkal, {p} g oqsil.\nBugun jami: {day} / {target} kkal.",
    "ru": "✅ Записал: <b>{name}</b> — ~{kcal} ккал, {p} г белка.\nСегодня всего: {day} / {target} ккал.",
    "en": "✅ Logged: <b>{name}</b> — ~{kcal} kcal, {p} g protein.\nToday total: {day} / {target} kcal.",
}


def meal_keyboard(lang: str, meal_id: int, summary: bool = False, share: list = ()) -> InlineKeyboardMarkup:
    labels = MEAL_BTN.get(lang, MEAL_BTN["uz"])
    rows = [[InlineKeyboardButton(text=labels[1], callback_data=f"mealrep:{meal_id}")]] if summary else []
    rows.append([InlineKeyboardButton(text=labels[0], callback_data=f"mealundo:{meal_id}"), *share])
    return InlineKeyboardMarkup(inline_keyboard=rows + get_webapp_keyboard(lang, "/nutrition").inline_keyboard)


async def meal_from_text(session, user: User, raw: str):
    """Matn bilan aytilgan ovqatni (ilovadagi mahalliy baza bilan) yozadi; ovqat emas yoki tanilmasa — None (AI murabbiyga)."""
    from datetime import timedelta

    from sqlalchemy import func

    from app.core.timeutil import local_day_start_utc
    from app.services.ai_vision import analyze_food_dish
    from app.services.retention_engine import update_daily_streak

    if not raw or "?" in raw or _ASK.search(raw) or not (_ATE.search(raw) or len(_QTY.findall(raw)) >= 1 and _FOODISH.search(raw)):
        return None
    if not await allowed("meal_text", user.tg_id, 20, 3600):
        return None
    try:  # avval mahalliy baza, tanimasa AI ("300ml sut, 2 dona lavlagi, sabzi salat" kabi ro'yxatlar ham)
        food = await analyze_food_dish(text_or_voice_input=raw, lang=user.lang, region=user.region.value)
    except Exception:
        log.info("meal text not recognized", exc_info=True)
        return None
    if not food or food.calories <= 0:
        return None
    start = local_day_start_utc(user)
    today_q = (MealLog.user_id == user.id, MealLog.logged_at >= start, MealLog.logged_at < start + timedelta(days=1))
    earlier = (await session.execute(select(func.count()).select_from(MealLog).where(*today_q))).scalar_one()
    meal = MealLog(user_id=user.id, dish_name=food.dish_name[:120], source_type="manual", kcal=food.calories,
                   protein_g=food.protein_g, carbs_g=food.carbs_g, fats_g=food.fats_g, ai_comment=food.coach_nutrition_tip)
    session.add(meal)
    streak = update_daily_streak(user)
    await session.flush()
    meal_id = meal.id  # commit'dan keyin obyekt eskiradi — id oldin olinadi
    day = (await session.execute(select(func.coalesce(func.sum(MealLog.kcal), 0)).where(*today_q))).scalar_one()
    await session.commit()
    text = MEAL_OK.get(user.lang, MEAL_OK["uz"]).format(name=html.escape(food.dish_name), kcal=food.calories, p=round(food.protein_g), day=round(day), target=user.target_kcal)
    # Butun kunni qayta yozgan bo'lsa (ertalab/tushlik/kechqurun…) — oldingilar ustiga ikki marta qo'shilmasin: almashtirish tugmasi
    summary = bool(earlier) and len(set(m.lower() for m in _MEALTIME.findall(raw))) >= 2
    if summary:
        text += "\n\n" + MEAL_SUMMARY.get(user.lang, MEAL_SUMMARY["uz"])
    if streak.get("gift"):
        text += "\n\n" + msg("streak_gift", user.lang, n=streak["streak"], d=streak["gift"])
    from app.bot.handlers.share import share_row

    return text, meal_keyboard(user.lang, meal_id, summary, await share_row(user.lang, meal_id))


async def _today_kcal(session, user: User) -> int:
    from datetime import timedelta

    from sqlalchemy import func

    from app.core.timeutil import local_day_start_utc

    start = local_day_start_utc(user)
    return round((await session.execute(select(func.coalesce(func.sum(MealLog.kcal), 0)).where(
        MealLog.user_id == user.id, MealLog.logged_at >= start, MealLog.logged_at < start + timedelta(days=1)))).scalar_one())


@router.callback_query(F.data.regexp(r"^meal(undo|rep):\d+$"))
async def handle_meal_button(callback: CallbackQuery):
    """↩️ bitta bot yozuvini o'chiradi; 🔁 shu yozuvdan tashqari bugungi boshqa yozuvlarni o'chiradi (kunlik ro'yxat qayta yozilganda)."""
    from datetime import timedelta

    from sqlalchemy import delete

    from app.core.timeutil import local_day_start_utc
    from app.services.retention_engine import revert_streak_if_idle

    kind, meal_id = callback.data[4:].split(":")
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == callback.from_user.id))).scalar_one_or_none()
        meal = await session.get(MealLog, int(meal_id))
        if not user or not meal or meal.user_id != user.id:  # boshqa odamning yozuvi yoki allaqachon o'chirilgan
            await callback.answer("—")
            return
        if kind == "undo":
            await session.delete(meal)
            await session.flush()
            await revert_streak_if_idle(session, user)
            n = 1
        else:
            start = local_day_start_utc(user)
            n = (await session.execute(delete(MealLog).where(
                MealLog.user_id == user.id, MealLog.id != meal.id, MealLog.logged_at >= start, MealLog.logged_at < start + timedelta(days=1)))).rowcount
        await session.commit()
        day = await _today_kcal(session, user)
        lang = user.lang
    tpl = (MEAL_UNDONE if kind == "undo" else MEAL_REPLACED).get(lang, MEAL_UNDONE["uz"] if kind == "undo" else MEAL_REPLACED["uz"])
    await callback.answer()
    try:
        await callback.message.edit_reply_markup(reply_markup=get_webapp_keyboard(lang, "/nutrition"))
    except TelegramBadRequest:
        pass
    await callback.message.answer(tpl.format(day=day, n=n))


@router.message(F.text & ~F.text.startswith("/"))
async def handle_text(message: Message):
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id))).scalar_one_or_none()
        if not user:
            await message.answer("/start")
            return
        lang, profile = user.lang, dict(user.ai_profile or {})

        if profile.get("step") == "stats":
            stats = parse_stats(message.text)
            if not stats:
                await message.answer(t(lang, "bad_stats"))
                return
            h, w, age = stats
            goal = profile.get("goal") if profile.get("goal") in GOAL_ADJUST else "recomp"
            targets = compute_targets(profile.get("sex", "male"), h, w, age, goal, user.archetype_id)
            user.height_cm, user.weight_kg, user.age = h, w, age
            for field, val in targets.items():
                setattr(user, field, val)
            profile.pop("step", None)
            user.ai_profile = profile
            first_time, user.is_onboarded = not user.is_onboarded, True
            trial = start_trial(user)  # reklama va'dasi: 1 hafta bepul — birinchi kundan to'liq ilova
            credit = await referral.credit_referrer(session, user) if first_time else None
            await session.commit()
            await referral.notify(credit)
            done = t(lang, "done").format(kcal=targets["target_kcal"], p=targets["target_protein_g"], c=targets["target_carbs_g"], f=targets["target_fats_g"])
            await message.answer(done + ("\n\n" + msg("trial_ok", lang) if trial else ""), reply_markup=get_webapp_keyboard(lang, community=True))
            return

        if not user.is_onboarded:
            step = profile.get("step") or "goal"
            await message.answer(t(lang, "finish"))
            if step in STEPS:
                await message.answer(t(lang, step), reply_markup=_keyboard(lang, step))
            return

        logged = await meal_from_text(session, user, message.text)
        if logged:
            await message.answer(logged[0], reply_markup=logged[1])
            return
        text = await coach_reply(user, message.text, session)
    await message.answer(html.escape(text))


async def _lang_of(tg_id: int) -> str:
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == tg_id))).scalar_one_or_none()
        return user.lang if user else "uz"


JAMOA = {
    "uz": "👥 <b>Iron Form jamoasi</b>\n🎁 Qo'shilganingiz uchun +5 kun PRO (bot avtomatik beradi)\n🔥 Har kuni 5 daqiqalik challenge — bajarib ✅ yozsangiz +1 kun PRO\n🏆 Kechqurun jamoa olovi TOP-10, savollarga asoschi javob beradi.",
    "ru": "👥 <b>Сообщество Iron Form</b>\n🎁 За вступление +5 дней PRO (бот начислит сам)\n🔥 Каждый день 5-минутный челлендж — выполнили и написали ✅, +1 день PRO\n🏆 Вечером ТОП-10 серий, основатель отвечает на вопросы.",
    "en": "👥 <b>Iron Form community</b>\n🎁 +5 days of PRO for joining (the bot adds it)\n🔥 A daily 5-minute challenge — do it, write ✅, get +1 day PRO\n🏆 Evening streak TOP-10, the founder answers questions.",
}


@router.message(Command("jamoa"))
async def handle_jamoa(message: Message):
    lang = await _lang_of(message.from_user.id)
    await message.answer(JAMOA.get(lang, JAMOA["uz"]), reply_markup=get_webapp_keyboard(lang, community=True))


@router.message(Command("app"))
async def handle_app(message: Message):
    lang = await _lang_of(message.from_user.id)
    await message.answer("🚀", reply_markup=get_webapp_keyboard(lang))


PRIVACY = {
    "uz": "🔒 Maxfiylik siyosati va foydalanish shartlari — qanday ma'lumot yig'amiz va uni qanday o'chirish mumkin:",
    "ru": "🔒 Политика конфиденциальности и условия — какие данные мы собираем и как их удалить:",
    "en": "🔒 Privacy policy and terms — what we collect and how to delete it:",
}


@router.message(Command("privacy"))
async def handle_privacy(message: Message):
    lang = await _lang_of(message.from_user.id)
    await message.answer(PRIVACY.get(lang, PRIVACY["uz"]), reply_markup=get_webapp_keyboard(lang, "/legal"))


@router.message(Command("help"))
async def handle_help(message: Message):
    await message.answer(t(await _lang_of(message.from_user.id), "help"))


GOAL_USAGE = {
    "uz": "🎯 Kimga o'xshamoqchisiz? Masalan: /goal Baki Hanma\nRasm bilan maqsad qo'yish Mini App → Profil bo'limida.",
    "ru": "🎯 На кого хотите быть похожим? Например: /goal Баки Ханма\nЦель по фото — в Mini App → Профиль.",
    "en": "🎯 Who do you want to look like? E.g. /goal Chris Bumstead\nGoal from a photo: Mini App → Profile.",
}


@router.message(Command("goal"))
async def handle_goal(message: Message):
    query = (message.text or "").partition(" ")[2].strip()[:500]
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id))).scalar_one_or_none()
        if not user or not user.is_onboarded:
            await message.answer("/start")
            return
        if not query:
            await message.answer(GOAL_USAGE.get(user.lang, GOAL_USAGE["uz"]))
            return
        if not await allowed("inspiration", user.id, 6, 60):
            await message.answer(t(user.lang, "slow_down"))
            return
        try:
            goal = await infer_goal(query, None, user.lang)
        except Exception:
            log.exception("goal inference failed")
            await message.answer(t(user.lang, "ai_off"))
            return
        apply_goal(user, goal, query, False)
        apply_targets(user)
        await session.commit()
        lang = user.lang
    await message.answer(html.escape(goal.summary), reply_markup=get_webapp_keyboard(lang))


RESCAN = {
    "uz": "📸 Yangi skan: oyna oldida old tomondan rasm yubor. Oldingisi bilan solishtirib, o'zgarishni ko'rsataman. (Rasm saqlanmaydi.)",
    "ru": "📸 Новый скан: отправь фото спереди перед зеркалом. Сравню с предыдущим и покажу изменения. (Фото не сохраняется.)",
    "en": "📸 New scan: send a front-facing mirror photo. I'll compare it with your previous scan. (The photo is never stored.)",
}


@router.message(Command("scan"))
async def handle_scan(message: Message):
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id))).scalar_one_or_none()
        if not user or not user.is_onboarded:
            await message.answer("/start")
            return
        user.ai_profile = {**(user.ai_profile or {}), "rescan": True}
        await session.commit()
        lang = user.lang
    await message.answer(RESCAN.get(lang, RESCAN["uz"]))
