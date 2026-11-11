import html

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandObject, CommandStart
from sqlalchemy import func, select
from app.bot.handlers.coach import MAX_STUDENTS
from app.core.database import async_session_maker
from app.db.models import GymDuel, User
from app.services import referral
from app.services.messages import msg
from app.services.region_engine import detect_user_region
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from app.core.config import settings
from app.bot.keyboards import get_language_keyboard, get_archetype_keyboard, get_webapp_keyboard
from app.services.progress import expire_duels

router = Router()

@router.message(CommandStart())
async def handle_start(message: Message, command: CommandObject):
    tg_user = message.from_user
    if not tg_user:
        return

    detected_lang = "uz"
    if tg_user.language_code in ["ru", "be", "kk"]:
        detected_lang = "ru"
    elif tg_user.language_code == "en":
        detected_lang = "en"

    inviter_name = None
    async with async_session_maker() as session:
        stmt = select(User).where(User.tg_id == tg_user.id)
        res = await session.execute(stmt)
        user = res.scalar_one_or_none()

        if not user:
            region = detect_user_region(lang_code=tg_user.language_code)
            user = User(
                tg_id=tg_user.id,
                username=tg_user.username,
                full_name=tg_user.full_name or "",
                lang=detected_lang,
                region=region
            )
            # Do'st havolasi (/start ref_<id>) faqat yangi foydalanuvchiga ishlaydi: eski akkauntni qayta "taklif" qilib bo'lmaydi
            ref_id = referral.parse_arg(command.args or "")
            inviter = (await session.get(User, ref_id)) if ref_id else None
            if inviter:
                user.referred_by = inviter.id
                inviter_name = inviter.full_name or (f"@{inviter.username}" if inviter.username else None)
            session.add(user)
            await session.flush()
        else:  # duel uchun @username dolzarb bo'lishi kerak
            user.username = tg_user.username
            user.full_name = tg_user.full_name or user.full_name

        # Do'st havolasi: /start duel_<challenger_tg_id> => 30 kunlik 1v1 avtomat ochiladi
        challenger = None
        challenger_lang = "uz"
        arg = command.args or ""
        if arg.startswith("duel_"):
            await expire_duels(session)
        if arg.startswith("duel_") and arg[5:].isdigit() and int(arg[5:]) != tg_user.id:
            challenger = (await session.execute(select(User).where(User.tg_id == int(arg[5:])))).scalar_one_or_none()
            if challenger:
                busy = (
                    await session.execute(
                        select(GymDuel.id).where(
                            GymDuel.status == "active",
                            GymDuel.challenger_id.in_([user.id, challenger.id])
                            | GymDuel.opponent_id.in_([user.id, challenger.id]),
                        ).limit(1)
                    )
                ).first()
                if busy:
                    challenger = None
                else:
                    challenger_lang = challenger.lang
                    session.add(GymDuel(challenger_id=challenger.id, opponent_id=user.id, duration_days=30))
        # Trener havolasi: /start coach_<kod> => shogird sifatida biriktiriladi (25 tagacha)
        coach_event = None
        if arg.startswith("coach_"):
            coach = (await session.execute(select(User).where(User.coach_code == arg[6:], User.is_coach.is_(True)))).scalar_one_or_none()
            if coach and coach.tg_id != tg_user.id:
                count = (await session.execute(select(func.count()).select_from(User).where(User.coach_id == coach.tg_id))).scalar_one()
                if count >= MAX_STUDENTS and user.coach_id != coach.tg_id:
                    coach_event = ("full", None)
                else:
                    user.coach_id = coach.tg_id
                    coach_event = ("linked", coach)
        user_lang = user.lang
        user_onboarded = user.is_onboarded
        await session.commit()

    if coach_event:
        kind, coach = coach_event
        if kind == "full":
            await message.answer(msg("coach_full", user_lang))
        else:
            await message.answer(msg("coach_linked", user_lang, name=html.escape(str(coach.full_name or coach.username or "—"))))
            await message.bot.send_message(coach.tg_id, msg("coach_new_student", coach.lang, name=html.escape(str(tg_user.full_name or tg_user.username or tg_user.id))))

    if challenger:
        who = html.escape(f"@{tg_user.username}" if tg_user.username else tg_user.full_name)
        await message.answer(msg("duel_started", detected_lang, name=html.escape(challenger.full_name or "—")))
        await message.bot.send_message(challenger.tg_id, msg("duel_accepted", challenger_lang, name=who))

    if inviter_name:
        await message.answer(referral.text("invited_by", detected_lang, name=html.escape(inviter_name)))

    if user_onboarded:  # sozlangan foydalanuvchi /start bosganda onboarding holati buzilmaydi
        await message.answer(msg("welcome_back", user_lang), reply_markup=get_webapp_keyboard(user_lang))
        return

    welcome_text = {
        "uz": (
            f"<b>Salom, {tg_user.first_name}! ⚡️</b>\n\n"
            "Men sening shaxsiy <b>AI Fitnes Murabbiyingman</b>.\n"
            "Bu yerda nazariya emas, haqiqiy zaldagi 'rabochniy' tizim ishlaydi.\n\n"
            "Avval muloqot tilini tanlab olamiz:"
        ),
        "ru": (
            f"<b>Привет, {tg_user.first_name}! ⚡️</b>\n\n"
            "Я твой персональный <b>AI Фитнес-Тренер</b>.\n"
            "Никакой сухой теории — только реальная рабочая система.\n\n"
            "Для начала выбери язык общения:"
        ),
        "en": (
            f"<b>Hey {tg_user.first_name}! ⚡️</b>\n\n"
            "I'm your personal <b>AI Strength & Conditioning Coach</b>.\n"
            "Real gym power, biomechanics, and direct results.\n\n"
            "First, choose your preferred language:"
        )
    }

    await message.answer(
        welcome_text.get(detected_lang, welcome_text["uz"]),
        reply_markup=get_language_keyboard()
    )


HERO_INTRO = {
    "uz": (
        "<b>🎯 1-QADAM: TANA MAQSADINGNI TANLA</b>\n\n"
        "Qaysi shakl sizga yaqin? Mashg'ulot va ovqat rejasi shunga moslanadi.\n"
        "💡 Rasmli ko'rinish Mini App ichida (Profil bo'limida)."
    ),
    "ru": (
        "<b>🎯 ШАГ 1: ВЫБЕРИ ЦЕЛЕВУЮ ФОРМУ ТЕЛА</b>\n\n"
        "Какой силуэт тебе ближе? Тренировки и питание подстроятся.\n"
        "💡 С картинками — в Mini App (раздел «Профиль»)."
    ),
    "en": (
        "<b>🎯 STEP 1: PICK YOUR TARGET PHYSIQUE</b>\n\n"
        "Which shape fits you best? Your training and nutrition adapt to it.\n"
        "💡 See illustrated cards in the Mini App (Profile)."
    ),
}


@router.callback_query(F.data.startswith("lang_"))
async def handle_language_choice(callback: CallbackQuery):
    lang = callback.data.split("_")[1]
    tg_id = callback.from_user.id

    async with async_session_maker() as session:
        stmt = select(User).where(User.tg_id == tg_id)
        res = await session.execute(stmt)
        user = res.scalar_one_or_none()
        if user:
            user.lang = lang
            await session.commit()

    hero_intro = HERO_INTRO

    # Asosiy yo'l — Mini App ichida rasmli, bosqichma-bosqich sozlash; bot savollari zaxira sifatida qoladi
    setup = {
        "uz": ("<b>👋 Keling, tanishamiz!</b>\n\nMaqsad, tajriba, bo'y-vazn va tana turini Mini App ichida rasmlar bilan 1 daqiqada sozlaymiz 👇", "🚀 Mini App'da sozlash", "💬 Botda davom etish"),
        "ru": ("<b>👋 Давай знакомиться!</b>\n\nЦель, опыт, рост-вес и тип фигуры настроим в Mini App с картинками за 1 минуту 👇", "🚀 Настроить в Mini App", "💬 Продолжить в боте"),
        "en": ("<b>👋 Let's get you set up!</b>\n\nGoal, experience, height/weight and physique — set up in the Mini App with pictures in 1 minute 👇", "🚀 Set up in Mini App", "💬 Continue in the bot"),
    }
    text, app_btn, bot_btn = setup.get(lang, setup["uz"])
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=app_btn, web_app=WebAppInfo(url=settings.WEBAPP_URL))],
        [InlineKeyboardButton(text=bot_btn, callback_data=f"botsetup_{lang}")],
    ])
    if settings.WEBAPP_URL.startswith("https://"):
        await callback.message.edit_text(text, reply_markup=kb)
    else:  # lokal http manzilni Telegram ochmaydi — bot savollari bilan davom etamiz
        await callback.message.edit_text(hero_intro.get(lang, hero_intro["uz"]), reply_markup=get_archetype_keyboard(lang))
    await callback.answer()


@router.callback_query(F.data.startswith("botsetup_"))
async def handle_bot_setup(callback: CallbackQuery):
    lang = callback.data.split("_")[1]
    await callback.message.edit_text(HERO_INTRO.get(lang, HERO_INTRO["uz"]), reply_markup=get_archetype_keyboard(lang))
    await callback.answer()
