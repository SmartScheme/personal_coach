from aiogram import F, Router
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery
from aiogram.filters import Command
import logging

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.database import async_session_maker
from app.db.models import PaymentOrder, User
from app.services.billing import grant_pro, start_trial
from app.services.card_pay import OPEN_STATES, admin_ids, confirm
from app.services.messages import msg

log = logging.getLogger(__name__)
router = Router()


PRO_CARD = {
    "uz": "💎 <b>Iron Form AI PRO</b> — har kuni yangi reja, cheksiz AI murabbiy, ovqat skaneri va battle'lar.\n\n💳 <b>Karta orqali (Humo/Uzcard): 9 900 so'm / hafta</b> yoki {price} so'm / oy — pastdagi tugma, ilovada 1 daqiqada.\n⭐ Yoki Telegram Stars bilan — quyidagi to'lov 👇",
    "ru": "💎 <b>Iron Form AI PRO</b> — новый план каждый день, безлимитный AI тренер, сканер еды и батлы.\n\n💳 <b>Картой (Humo/Uzcard): 9 900 сум / неделя</b> или {price} сум / мес — кнопка ниже, в приложении за 1 минуту.\n⭐ Или Telegram Stars — оплата ниже 👇",
    "en": "💎 <b>Iron Form AI PRO</b> — a fresh plan every day, unlimited AI coach, food scanner and battles.\n\n💳 <b>By card (Humo/Uzcard): 9 900 UZS / week</b> or {price} UZS / month — button below, 1 minute in the app.\n⭐ Or pay with Telegram Stars below 👇",
}
CARD_BTN = {"uz": "💳 Karta bilan to'lash", "ru": "💳 Оплатить картой", "en": "💳 Pay by card"}


@router.message(Command("pro"))
async def handle_pro(message: Message):
    """PRO: avval karta varianti (mahalliy, so'mda — ko'pchilik uchun qulay), keyin Telegram Stars invoice"""
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

    from app.services.billing import price_uzs
    from app.services.card_pay import card_enabled

    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id))).scalar_one_or_none()
    if user and card_enabled() and settings.WEBAPP_URL.startswith("https://"):
        lang = user.lang if user.lang in PRO_CARD else "uz"
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=CARD_BTN[lang], web_app=WebAppInfo(url=f"{settings.WEBAPP_URL}/profile?pro=1"))]])
        await message.answer(PRO_CARD[lang].format(price=f"{price_uzs(user):,}".replace(",", " ")), reply_markup=kb)
    await message.answer_invoice(
        title="Iron Form AI PRO",
        description=f"{settings.PRO_DAYS} kunlik PRO obuna",
        payload=f"pro:{message.from_user.id}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label="PRO", amount=settings.PRO_STARS_PRICE)],
    )


STATS_SQL = """
with act as (
  select user_id, logged_at t from meal_logs
  union all select user_id, created_at from workout_sessions where is_completed
  union all select user_id, created_at from progress_photos
), days as (select user_id, count(distinct date(t)) d from act group by user_id)
select
  (select count(*) from users), (select count(*) from users where is_onboarded),
  (select count(*) from users where created_at > now() - interval '24 hours'),
  (select count(*) from users where created_at > now() - interval '7 days'),
  (select count(distinct user_id) from act where t > now() - interval '24 hours'),
  (select count(distinct user_id) from act where t > now() - interval '7 days'),
  (select count(*) from days), (select count(*) from days where d >= 2),
  (select count(distinct user_id) from workout_sessions where is_completed),
  (select count(distinct user_id) from meal_logs), (select count(distinct user_id) from progress_photos),
  (select count(*) from users where subscription_tier = 'TRIAL' and is_pro and pro_expires_at < now() + interval '48 hours'),
  (select count(*) from payment_orders where state = 'paid'),
  (select count(*) from users where ai_profile ? 'train_time')
"""
# shortcut: kunlar UTC sanasi bo'yicha (mahalliy emas) — taxminiy kogorta; aniq kerak bo'lsa user.timezone bilan hisoblash


@router.message(Command("stats"))
async def handle_stats(message: Message):
    """Faqat admin: o'sish va qaytib kelish (retention) — har o'zgarishdan keyin natijani raqam bilan ko'rish uchun."""
    from sqlalchemy import text

    if message.from_user.id not in admin_ids():
        return
    async with async_session_maker() as session:
        r = (await session.execute(text(STATS_SQL))).one()
    total, onb, new24, new7, act24, act7, used, back, wk, ml, sc, ending, paid, tt = r
    pct = lambda a, b: f"{round(100 * a / b)}%" if b else "—"
    await message.answer(
        "📈 <b>Iron Form AI — statistika</b>\n\n"
        f"👥 Jami: <b>{total}</b> · ro'yxatdan o'tgan: {onb} ({pct(onb, total)})\n"
        f"🆕 Yangi: 24 soat — {new24}, 7 kun — {new7}\n\n"
        f"🔥 Faol (ovqat/mashq/skan): 24 soat — <b>{act24}</b>, 7 kun — {act7}\n"
        f"✅ Kamida 1 marta ishlatgan: {used} ({pct(used, onb)})\n"
        f"🔁 <b>2+ kun qaytgan: {back}</b> ({pct(back, used)})\n\n"
        f"💪 Mashq: {wk} · 🍽 Ovqat: {ml} · 📸 Skan: {sc} · ⏰ Zal vaqti: {tt}\n"
        f"⏳ Trial 48 soatda tugaydi: {ending} · 💳 To'langan: {paid}"
    )


WDONE = {
    "uz": ("✅ <b>Mashq yozildi!</b> {n} ta mashq, {sets} ta set. 🔥 Olov: {streak} kun. Zo'r ish!", "Bugungi mashq allaqachon yozilgan 👍"),
    "ru": ("✅ <b>Тренировка записана!</b> Упражнений: {n}, подходов: {sets}. 🔥 Серия: {streak} дн. Отлично!", "Сегодняшняя тренировка уже записана 👍"),
    "en": ("✅ <b>Workout logged!</b> {n} exercises, {sets} sets. 🔥 Streak: {streak} days. Great job!", "Today's workout is already logged 👍"),
}


@router.callback_query(F.data == "wdone")
async def handle_workout_done(callback: CallbackQuery):
    """Bir bosishda mashqni yozish: bugungi rejadagi mashqlar rejadagi set/vazn bilan "bajarildi" deb saqlanadi
    (har setni alohida belgilash erinchoqlik tug'diradi — odat buzilmasin)."""
    from datetime import datetime, timezone

    from fastapi import HTTPException
    from sqlalchemy import func

    from app.api.v1.workout import CompleteWorkout, _build_plan, _completed_count, complete_workout
    from app.core.timeutil import local_day_start_utc
    from app.db.models import DifficultyMode, WorkoutSession

    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == callback.from_user.id))).scalar_one_or_none()
        if not user:
            await callback.answer("/start", show_alert=True)
            return
        ok_t, dup_t = WDONE.get(user.lang, WDONE["uz"])
        today = (await session.execute(select(func.count()).select_from(WorkoutSession).where(
            WorkoutSession.user_id == user.id, WorkoutSession.is_completed.is_(True),
            WorkoutSession.created_at >= local_day_start_utc(user)))).scalar_one()
        if today:  # ikki marta bosilsa — takror yozilmaydi
            await callback.answer(dup_t, show_alert=True)
            return
        plan = await _build_plan(session, user, DifficultyMode.MIDDLE, await _completed_count(session, user))
        body = CompleteWorkout(mode=DifficultyMode.MIDDLE, duration_minutes=45, day=(plan.get("program") or {}).get("day"), exercises=[
            {"exercise_id": e["exercise_id"], "working_sets": [{"weight": e.get("working_weight") or 0, "reps": int(str(e["reps_range"]).split("-")[0] or 8), "done": True}
                                                              for _ in range(e["working_sets_count"])]}
            for e in plan["exercises"]])
        try:
            res = await complete_workout(body, user, session)
        except HTTPException as exc:
            await callback.answer(msg("trial_used", user.lang) if exc.status_code == 402 else "⚠️", show_alert=True)
            return
        await session.commit()
        sets = sum(len(e.working_sets) for e in body.exercises)
        streak = (res.get("streak_info") or {}).get("streak", user.current_streak_days)
    await callback.answer()
    await callback.message.answer(ok_t.format(n=len(body.exercises), sets=sets, streak=streak))


@router.message(Command("invite"))
async def handle_invite(message: Message):
    """Do'st taklifi: shaxsiy havola + "Do'stga yuborish" tugmasi (1 do'st = 3 kun PRO)."""
    from app.services import referral

    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id))).scalar_one_or_none()
        if not user:
            await message.answer("/start")
            return
        text = await referral.invite_message(session, user)
    await message.answer(text, reply_markup=referral.share_keyboard(user))


@router.message(Command("trial"))
async def handle_trial(message: Message):
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id).with_for_update())).scalar_one_or_none()
        if not user:
            await message.answer("/start")
            return
        ok = start_trial(user)
        lang = user.lang
        await session.commit()
    await message.answer(msg("trial_ok" if ok else "trial_used", lang))


@router.pre_checkout_query()
async def handle_pre_checkout(query: PreCheckoutQuery):
    # Faqat o'zi uchun (payload tg_id bilan mos) va to'g'ri summa
    ok = query.invoice_payload == f"pro:{query.from_user.id}" and query.total_amount == settings.PRO_STARS_PRICE
    await query.answer(ok=ok, error_message=None if ok else "Invalid invoice")


@router.message(F.successful_payment)
async def handle_successful_payment(message: Message):
    """To'lov tasdiqlangach PRO yoqiladi. telegram_payment_charge_id bo'yicha takroriy update PRO'ni ikki marta bermaydi."""
    payment = message.successful_payment
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id).with_for_update())).scalar_one_or_none()
        if not user:
            log.error("Stars payment from unknown user: charge_id=%s tg_id=%s", payment.telegram_payment_charge_id, message.from_user.id)
            return
        try:
            async with session.begin_nested():
                session.add(PaymentOrder(user_id=user.id, provider="stars", amount_tiyin=payment.total_amount, state="paid",
                                         payme_id=payment.telegram_payment_charge_id, payme_state=2))
                await session.flush()
        except IntegrityError:
            return  # bu to'lov allaqachon qayta ishlangan
        grant_pro(user)
        lang = user.lang
        await session.commit()
    await message.answer(msg("pro_ok", lang))


@router.callback_query(F.data.regexp(r"^card_(ok|no):\d+$"))
async def handle_card_decision(callback: CallbackQuery):
    """Admin karta to'lovini qo'lda tasdiqlaydi yoki rad etadi (bank ilovasida summani ko'rib)."""
    if callback.from_user.id not in admin_ids():
        await callback.answer("Ruxsat yo'q", show_alert=True)
        return
    action, oid = callback.data[5:].split(":")
    async with async_session_maker() as session:
        order = await session.get(PaymentOrder, int(oid), with_for_update=True)
        if not order or order.provider != "card" or order.state not in OPEN_STATES:
            await callback.answer(f"Allaqachon yopilgan: {order.state if order else '—'}", show_alert=True)
            return
        user = None
        if action == "ok":
            user = await confirm(session, order)
        else:
            order.state = "cancelled"
            user = await session.get(User, order.user_id) if order.user_id else None
        tg_id, lang = (user.tg_id, user.lang) if user else (None, "uz")
        await session.commit()
    if tg_id:
        try:
            await callback.bot.send_message(tg_id, msg("pro_ok" if action == "ok" else "card_rejected", lang))
        except Exception:
            log.exception("card decision notify failed")
    await callback.answer("✅ PRO yoqildi" if action == "ok" else "❌ Rad etildi")
    note = "\n\n✅ Tasdiqlandi" if action == "ok" else "\n\n❌ Rad etildi"
    try:
        if callback.message.photo:
            await callback.message.edit_caption(caption=(callback.message.caption or "") + note)
        else:
            await callback.message.edit_text((callback.message.text or "") + note)
    except Exception:
        pass
