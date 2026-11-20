import html

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandObject, CommandStart
from sqlalchemy import func, select
from app.bot.handlers.coach import MAX_STUDENTS
from app.core.database import async_session_maker
from app.db.models import User
from app.services import referral, social
from app.services.messages import msg
from app.services.region_engine import detect_user_region
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from app.core.config import settings
from app.bot.keyboards import get_language_keyboard, get_archetype_keyboard, get_webapp_keyboard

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
        challenger = invite = invite_id = None
        arg = command.args or ""
        if arg.startswith("duel_") and arg[5:].isdigit() and int(arg[5:]) != tg_user.id:
            challenger = (await session.execute(select(User).where(User.tg_id == int(arg[5:])))).scalar_one_or_none()
            invite = None
            if challenger:
                await session.flush()  # yangi foydalanuvchi id'si kerak
                invite, _ = await social.invite(session, challenger, user)  # havola bosilsa ham qabul qilish so'raladi
            if not invite:
                challenger = None
            invite_id = invite.id if invite else None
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
        await message.answer(social.text("battle_invite", user_lang, name=html.escape(social.display_name(challenger))),
                             reply_markup=social.invite_keyboard(user_lang, invite_id))

    if inviter_name:
        await message.answer(referral.text("invited_by", detected_lang, name=html.escape(inviter_name)))

    if user_onboarded:  # sozlangan foydalanuvchi /start bosganda onboarding holati buzilmaydi
        await message.answer(msg("welcome_back", user_lang), reply_markup=get_webapp_keyboard(user_lang))
        return

    # Til so'ralmaydi (Telegram tilidan aniqlanadi) — birinchi xabardayoq sozlash tugmasi; yangilar shu yerda ketib qolayotgan edi
    text, kb = setup_message(user_lang)
    hello = {"uz": "<b>Salom, {n}! ⚡️</b> Men shaxsiy AI fitnes murabbiyingizman.\n\n", "ru": "<b>Привет, {n}! ⚡️</b> Я твой персональный AI фитнес-тренер.\n\n", "en": "<b>Hey {n}! ⚡️</b> I'm your personal AI fitness coach.\n\n"}
    await message.answer(hello.get(user_lang, hello["uz"]).format(n=html.escape(tg_user.first_name or "")) + text, reply_markup=kb)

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

    text, kb = setup_message(lang)
    try:
        await callback.message.edit_text(text, reply_markup=kb)
    except TelegramBadRequest:  # o'sha tilni qayta bosdi — xabar o'zgarmagan
        pass
    await callback.answer()


def setup_message(lang: str):
    """Sozlashga chaqiruvchi xabar: asosiy yo'l — Mini App, zaxira — bot savollari; pastda til almashtirish."""
    setup = {
        "uz": ("<b>👋 Keling, tanishamiz!</b>\n\nMaqsad, tajriba, bo'y-vazn va tana turini Mini App ichida rasmlar bilan 1 daqiqada sozlaymiz 👇", "🚀 Mini App'da sozlash", "💬 Botda davom etish"),
        "ru": ("<b>👋 Давай знакомиться!</b>\n\nЦель, опыт, рост-вес и тип фигуры настроим в Mini App с картинками за 1 минуту 👇", "🚀 Настроить в Mini App", "💬 Продолжить в боте"),
        "en": ("<b>👋 Let's get you set up!</b>\n\nGoal, experience, height/weight and physique — set up in the Mini App with pictures in 1 minute 👇", "🚀 Set up in Mini App", "💬 Continue in the bot"),
    }
    text, app_btn, bot_btn = setup.get(lang, setup["uz"])
    langs = get_language_keyboard().inline_keyboard[0]
    if not settings.WEBAPP_URL.startswith("https://"):  # lokal http manzilni Telegram ochmaydi — bot savollari bilan
        return HERO_INTRO.get(lang, HERO_INTRO["uz"]), InlineKeyboardMarkup(inline_keyboard=get_archetype_keyboard(lang).inline_keyboard + [langs])
    return text, InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=app_btn, web_app=WebAppInfo(url=settings.WEBAPP_URL))],
        [InlineKeyboardButton(text=bot_btn, callback_data=f"botsetup_{lang}")],
        langs,
    ])


@router.callback_query(F.data.startswith("botsetup_"))
async def handle_bot_setup(callback: CallbackQuery):
    lang = callback.data.split("_")[1]
    await callback.message.edit_text(HERO_INTRO.get(lang, HERO_INTRO["uz"]), reply_markup=get_archetype_keyboard(lang))
    await callback.answer()


@router.callback_query(F.data.regexp(r"^bt:(acc|dec):\d+$"))
async def handle_battle_answer(callback: CallbackQuery):
    """Battle taklifiga javob: qabul qilinsa ikkala tomonga «boshlandi», rad etilsa chaqiruvchiga xabar."""
    _, kind, duel_id = callback.data.split(":")
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == callback.from_user.id))).scalar_one_or_none()
        if not user:
            await callback.answer("/start")
            return
        d, result = await social.respond(session, int(duel_id), user, kind == "acc")
        await session.commit()
        challenger = await session.get(User, d.challenger_id) if d else None
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
    if result in ("gone", "busy"):
        await callback.answer(social.text("battle_" + result, user.lang), show_alert=True)
        return
    await callback.answer()
    if result == "accepted":
        await social.notify_start(callback.bot, challenger, user)
    else:
        await callback.message.answer("👌")
        try:
            await callback.bot.send_message(challenger.tg_id, social.text("battle_declined", challenger.lang, name=social.display_name(user)))
        except TelegramBadRequest:
            pass
