import asyncio
import html
import logging
from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from aiogram.exceptions import TelegramAPIError
from sqlalchemy import select

from app.bot.bot_instance import bot
from app.core.config import settings
from app.core.database import async_session_maker
from app.core.redis import get_redis
from app.db.models import SubscriptionTier, User
from app.services import referral
from app.services.billing import start_offer
from app.services.messages import msg
from app.services.progress import transformation
from app.services.retention_engine import detect_muscle_decay_alerts, streak_state

log = logging.getLogger(__name__)

# Spetsifikatsiya 10-bo'lim, 4-ilgak: tongda / tushlikda / kechqurun
# Kuniga 2 ta: ertalab (nonushta) va kechqurun (shaxsiy hisobot). Ortiqcha umumiy xabar — bloklashga olib keladi.
NUDGES = {
    "08:30": {
        "uz": "🥚 Xayrli tong! Nonushtada oqsilni unutma (tuxum, tvorog). Nima yeding? Rasmini yubor yoki shunchaki yoz — masalan: «2 ta tuxum va non yedim».",
        "ru": "🥚 Доброе утро! Не забудь белок на завтрак (яйца, творог). Что съел? Пришли фото или просто напиши — например: «съел 2 яйца и хлеб».",
        "en": "🥚 Good morning! Get protein at breakfast (eggs, cottage cheese). What did you eat? Send a photo or just type — e.g. “I ate 2 eggs and bread”.",
    },
}


async def _send(tg_id: int, text: str, kb=None) -> None:
    try:
        await bot.send_message(tg_id, text, reply_markup=kb)
    except TelegramAPIError as exc:  # foydalanuvchi botni bloklagan bo'lishi mumkin
        log.warning("nudge to %s failed: %s", tg_id, exc)
    await asyncio.sleep(0.05)  # Telegram limiti ~30 xabar/sek


DIET_EVERY_DAYS, DIET_STOP_DAYS = 3, 21


async def idle_days(u: User) -> float:
    """Oxirgi faollikdan beri kunlar: ovqat/mashq (streak_last_date), ilovani ochish (Redis seen) yoki ro'yxatdan o'tish."""
    from datetime import timezone

    marks = [u.created_at, u.streak_last_date]
    try:
        seen = await get_redis().get(f"seen:{u.id}")
        if seen:
            marks.append(datetime.fromtimestamp(int(seen), tz=timezone.utc))
    except Exception:
        pass
    marks = [m if m.tzinfo else m.replace(tzinfo=timezone.utc) for m in marks if m]
    return (datetime.now(timezone.utc) - max(marks)).total_seconds() / 86400


async def may_nudge(u: User, active_only: bool = False) -> bool:
    """Eslatmalar dietasi: faol (2 kun) — har doim; 3–21 kun faol emas — 3 kunda ko'pi bilan 1 ta; undan ko'p — yo'q.
    Faol bo'lmaganga kuniga 2 ta xabar uni qaytarmaydi, bloklashga olib keladi (30% bloklagan edi)."""
    d = await idle_days(u)
    if d <= 2:
        return True
    if active_only or d > DIET_STOP_DAYS:
        return False
    return bool(await get_redis().set(f"diet:{u.id}", "1", nx=True, ex=DIET_EVERY_DAYS * 86400))


def _in_tz(tz_name: str):
    """Shu vaqt zonasidagi foydalanuvchilar (zonasi noma'lumlar — server zonasida)."""
    from sqlalchemy import func

    return func.coalesce(User.timezone, settings.TIMEZONE) == tz_name


async def _zones() -> set:
    """Foydalanuvchilar telefonlaridagi barcha vaqt zonalari + server zonasi."""
    from app.core.timeutil import valid_tz

    async with async_session_maker() as session:
        names = (await session.execute(select(User.timezone).where(User.timezone.is_not(None)).distinct())).scalars().all()
    return {settings.TIMEZONE} | {n for n in names if valid_tz(n)}


REPORT = {
    "uz": {"head": "📊 <b>Bugungi kuning:</b> {kcal} / {tk} kkal · oqsil {p} / {tp} g",
           "protein": "💡 Oqsil yetmayapti: uxlashdan oldin 200 g tvorog (+34 g) yoki 3 ta tuxum (+19 g).",
           "over": "⚠️ Me'yordan {x} kkal ko'p — ertaga kechki ovqatni yengilroq qiling.",
           "good": "✅ Zo'r kun — me'yorga yaqin!",
           "empty": "🍽 Bugun hali ovqat yozilmadi. 🎙 Ovozli xabar yubor yoki yoz — masalan: «tushlikka osh, kechqurun salat yedim» — men hisoblayman.",
           "streak": "🔥 Olov: {n} kun — ertaga ham davom eting!", "save": "🔥 {n} kunlik olovingni saqla — bugun bitta ovqatni yoz!"},
    "ru": {"head": "📊 <b>Твой день:</b> {kcal} / {tk} ккал · белок {p} / {tp} г",
           "protein": "💡 Не хватает белка: перед сном 200 г творога (+34 г) или 3 яйца (+19 г).",
           "over": "⚠️ На {x} ккал больше нормы — завтра ужин полегче.",
           "good": "✅ Отличный день — близко к норме!",
           "empty": "🍽 Сегодня еда ещё не записана. 🎙 Отправь голосовое или напиши — например: «на обед плов, вечером салат» — посчитаю.",
           "streak": "🔥 Серия: {n} дн. — продолжай завтра!", "save": "🔥 Сохрани серию {n} дн. — запиши хотя бы один приём пищи!"},
    "en": {"head": "📊 <b>Your day:</b> {kcal} / {tk} kcal · protein {p} / {tp} g",
           "protein": "💡 Protein is short: before bed 200 g cottage cheese (+34 g) or 3 eggs (+19 g).",
           "over": "⚠️ {x} kcal over target — go lighter at dinner tomorrow.",
           "good": "✅ Great day — right on target!",
           "empty": "🍽 No food logged today. 🎙 Send a voice note or type it — e.g. “rice for lunch, salad for dinner” — I'll count it.",
           "streak": "🔥 Streak: {n} days — keep it going tomorrow!", "save": "🔥 Save your {n}-day streak — log one meal today!"},
}


def evening_report(u: User, kcal: float, protein: float, meals: int, today, tz) -> str:
    """Kechki shaxsiy hisobot: bugungi raqamlar + bitta aniq maslahat (umumiy "olov o'chmoqda" o'rniga)."""
    t = REPORT.get(u.lang, REPORT["uz"])
    last = u.streak_last_date.astimezone(tz).date() if u.streak_last_date else None
    streak = u.current_streak_days or 0
    if not meals:
        return t["empty"] + ("\n" + t["save"].format(n=streak) if streak and last != today else "")
    tk, tp = u.target_kcal or 2400, u.target_protein_g or 150
    lines = [t["head"].format(kcal=round(kcal), tk=tk, p=round(protein), tp=tp)]
    if tp - protein >= 25:
        lines.append(t["protein"])
    elif kcal > tk * 1.1:
        lines.append(t["over"].format(x=round(kcal - tk)))
    else:
        lines.append(t["good"])
    if streak:
        lines.append(t["streak"].format(n=streak))
    return "\n".join(lines)


STREAK_RISK = {
    "uz": "🔥 <b>{n} kunlik olovingiz bugun hali yoqilmadi</b> — yarim tungacha 2 soat qoldi.\n\nSaqlash oson: bugun nima yeganingizni shu yerga yozing yoki ovoz bilan ayting (masalan: «osh yedim»). Yoki 10 daqiqalik uy mashqi 👇",
    "ru": "🔥 <b>Ваша серия {n} дн. сегодня ещё не продлена</b> — до полуночи 2 часа.\n\nПросто напишите или скажите голосом, что ели сегодня (например: «ел плов»). Или 10-минутная тренировка дома 👇",
    "en": "🔥 <b>Your {n}-day streak isn't lit today yet</b> — 2 hours to midnight.\n\nJust type or say by voice what you ate today (e.g. \"had plov\"). Or a 10-minute home workout 👇",
}


async def send_streak_risk(tz_name: str) -> None:
    """22:00 (mahalliy): olovi 2+ kun va bugun hech narsa qilmaganlarga — yo'qotish qo'rquvi eng kuchli qaytaruvchi."""
    from app.bot.keyboards import get_webapp_keyboard

    async with async_session_maker() as session:
        users = (await session.execute(select(User).where(
            User.is_onboarded.is_(True), _in_tz(tz_name), User.current_streak_days >= 2))).scalars().all()
    for u in users:
        st = streak_state(u)
        if st["days"] >= 2 and not st["today"]:
            text = STREAK_RISK.get(u.lang, STREAK_RISK["uz"]).format(n=st["days"])
            await _send(u.tg_id, text, get_webapp_keyboard(u.lang, "/workout?quick=1"))


ACTIVATE = {
    "uz": "👋 Siz botga kirdingiz, lekin shaxsiy rejangiz hali tayyor emas.\n\n<b>1 daqiqa</b>: maqsad, bo'y-vazn — va AI sizga mashq + ovqat rejasini tuzadi. 7 kun PRO bepul 🎁",
    "ru": "👋 Вы зашли в бот, но ваш личный план ещё не готов.\n\n<b>1 минута</b>: цель, рост-вес — и AI составит план тренировок и питания. 7 дней PRO бесплатно 🎁",
    "en": "👋 You joined, but your personal plan isn't ready yet.\n\n<b>1 minute</b>: goal, height/weight — and AI builds your workout + meal plan. 7 days of PRO free 🎁",
}
STALLED_FRIEND = {
    "uz": "👀 Do'stingiz <b>{name}</b> havolangiz orqali kirdi, lekin sozlashni tugatmadi. Unga bir yozib qo'ying — tugatsa sizga <b>+3 kun PRO</b>.",
    "ru": "👀 Ваш друг <b>{name}</b> зашёл по вашей ссылке, но не закончил настройку. Напишите ему — закончит, и вам <b>+3 дня PRO</b>.",
    "en": "👀 Your friend <b>{name}</b> joined via your link but hasn't finished setup. Ping them — when they do, you get <b>+3 days of PRO</b>.",
}


async def finish_battles() -> None:
    """Muddati tugagan battle'larni yopadi, sovg'a beradi va ikkala tomonga natijani yozadi."""
    from app.services import social

    async with async_session_maker() as session:
        notes = []
        for d in await social.due_battles(session):
            notes += await social.finish_battle(session, d)
        await session.commit()
    for tg_id, lang, kind, my, other, name, days in notes:
        await _send(tg_id, social.text("battle_" + (kind if days or kind == "win" else "idle"), lang, my=my, other=other, name=name, days=days))


async def give_week_prizes() -> None:
    """Dushanba: o'tgan haftaning TOP-3 iga PRO kunlar + guruhda e'lon (faqat ism)."""
    from datetime import timedelta

    from app.services import social

    begin = social.week_start() - timedelta(days=7)
    if not await get_redis().set(f"week_prize:{begin.date()}", "1", nx=True, ex=14 * 86400):
        return
    async with async_session_maker() as session:
        winners = await social.week_winners(session, begin)
        for u, _, days in winners:
            social.grant_pro(u, days)
        await session.commit()
        rows = [(u.tg_id, u.lang, social.display_name(u), p, days) for u, p, days in winners]
    medals = ["🥇", "🥈", "🥉"]
    for i, (tg_id, lang, _, p, days) in enumerate(rows):
        await _send(tg_id, social.text("week_prize", lang, place=i + 1, pts=p, days=days))
    if rows and settings.COMMUNITY_CHAT_ID:
        lines = "\n".join(f"{medals[i]} {html.escape(name)} — {p} ball (+{days} kun PRO)" for i, (_, _, name, p, days) in enumerate(rows))
        try:
            await bot.send_message(settings.COMMUNITY_CHAT_ID, f"🏆 <b>HAFTA G'OLIBLARI</b>\n\n{lines}\n\nYangi hafta boshlandi — reyting 0 dan. Ilovada: Arena → Reyting 💪")
        except TelegramAPIError as exc:
            log.warning("week prize post failed: %s", exc)


async def send_activation_reminders() -> None:
    """Har soat: /start bosib 2–24 soat ichida sozlashni tugatmaganlarga bitta eslatma (+ taklif qilgan do'stga), faqat ularning kunduzgi vaqtida."""
    import html
    from datetime import timedelta, timezone

    from app.bot.handlers.start import setup_message
    from app.core.timeutil import local_tz

    now = datetime.now(timezone.utc)
    async with async_session_maker() as session:
        users = (await session.execute(select(User).where(
            User.is_onboarded.is_(False), User.created_at <= now - timedelta(hours=2), User.created_at >= now - timedelta(hours=24)))).scalars().all()
        for u in users:
            if not 9 <= datetime.now(local_tz(u)).hour < 22 or not await get_redis().set(f"activate:{u.id}", "1", nx=True, ex=30 * 86400):
                continue
            _, kb = setup_message(u.lang)
            await _send(u.tg_id, ACTIVATE.get(u.lang, ACTIVATE["uz"]), kb)
            ref = await session.get(User, u.referred_by) if u.referred_by else None
            if ref:
                name = html.escape(u.full_name or (f"@{u.username}" if u.username else "—"))
                await _send(ref.tg_id, STALLED_FRIEND.get(ref.lang, STALLED_FRIEND["uz"]).format(name=name))


async def _run_slot(slot: str, tz: ZoneInfo) -> None:
    from datetime import timedelta

    from sqlalchemy import func

    from app.bot.keyboards import get_webapp_keyboard
    from app.db.models import MealLog

    in_tz = _in_tz(tz.key)
    now_local = datetime.now(tz)
    today = now_local.date()
    async with async_session_maker() as session:
        users = (await session.execute(select(User).where(User.is_onboarded.is_(True), in_tz))).scalars().all()
        day = {}
        if slot == "20:30" and users:
            start = now_local.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(ZoneInfo("UTC"))
            rows = (await session.execute(
                select(MealLog.user_id, func.sum(MealLog.kcal), func.sum(MealLog.protein_g), func.count())
                .where(MealLog.user_id.in_([u.id for u in users]), MealLog.logged_at >= start, MealLog.logged_at < start + timedelta(days=1))
                .group_by(MealLog.user_id)
            )).all()
            day = {uid: (k or 0, p or 0, n) for uid, k, p, n in rows}
    for u in users:
        if not await may_nudge(u, active_only=slot != "20:30"):  # ertalabgisi faqat faollarga; kechki hisobot — dieta bilan
            continue
        if slot == "20:30":
            kcal, protein, meals = day.get(u.id, (0, 0, 0))
            text = evening_report(u, kcal, protein, meals, today, tz)
            alerts = detect_muscle_decay_alerts(u, u.lang)
            if alerts:
                text += "\n\n" + alerts[0]
            await _send(u.tg_id, text, get_webapp_keyboard(u.lang, "/nutrition"))
        else:
            text = NUDGES[slot].get(u.lang, NUDGES[slot]["uz"])
            if u.archetype_id == "guts_berserk":  # kreatin eslatmasi alohida xabar emas — ertalabgisiga qo'shiladi
                text += "\n" + msg("creatine", u.lang)
            await _send(u.tg_id, text)


STATS_TEXT = {
    "uz": ("📊 Sizning natijangiz: ", "{n} ta mashq", "🔥 {n} kunlik streak", "{n} ta ovqat yozildi", "📸 yog' {n}%"),
    "ru": ("📊 Ваш результат: ", "тренировок: {n}", "🔥 серия {n} дн.", "записано блюд: {n}", "📸 жир {n}%"),
    "en": ("📊 Your progress: ", "{n} workouts", "🔥 {n}-day streak", "{n} meals logged", "📸 body fat {n}%"),
}


async def _stats_line(session, u: User) -> str:
    """Haqiqiy ko'rsatkichlar: yo'qotish hissi uydirma raqamdan emas, foydalanuvchining o'z natijasidan."""
    from sqlalchemy import func

    from app.db.models import BodyScan, MealLog, WorkoutSession

    workouts = (await session.execute(select(func.count()).select_from(WorkoutSession).where(
        WorkoutSession.user_id == u.id, WorkoutSession.is_completed.is_(True)))).scalar_one()
    meals = (await session.execute(select(func.count()).select_from(MealLog).where(MealLog.user_id == u.id))).scalar_one()
    scan = (await session.execute(select(BodyScan).where(BodyScan.user_id == u.id).order_by(BodyScan.created_at.desc()).limit(1))).scalar_one_or_none()
    head, w, s, m, b = STATS_TEXT.get(u.lang, STATS_TEXT["uz"])
    bf = f"{scan.estimated_bf_min:g}–{scan.estimated_bf_max:g}" if scan else ""
    parts = [p.format(n=n) for p, n in ((w, workouts), (s, u.current_streak_days or 0), (m, meals), (b, bf)) if n]
    return head + " • ".join(parts) + "\n\n" if parts else ""


def _som(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def _offer_keyboard(u: User, share_kb):
    """Chegirma xabari: birinchi qatorda to'lov oynasi (ilovada Profil → PRO), keyin do'st taklifi tugmalari."""
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

    if not settings.WEBAPP_URL.startswith("https://"):
        return share_kb
    label = {"uz": "💳 PRO — {p} so'm", "ru": "💳 PRO — {p} сум", "en": "💳 PRO — {p} so'm"}.get(u.lang, "💳 PRO — {p} so'm")
    pay = InlineKeyboardButton(text=label.format(p=_som(settings.OFFER_PRICE_UZS)), web_app=WebAppInfo(url=f"{settings.WEBAPP_URL}/profile?pro=1"))
    return InlineKeyboardMarkup(inline_keyboard=[[pay], *share_kb.inline_keyboard])


async def send_pro_expiry_notices() -> None:
    """Kuniga bir marta: tugashiga 24 soatdan kam qolganlarga eslatma; muddati o'tganlarni FREE ga o'tkazib, "PRO tugadi" xabari.
    is_pro=False qilingani uchun "tugadi" xabari bir martagina boradi (server bir necha kun o'chiq bo'lsa ham o'tkazib yuborilmaydi)."""
    from datetime import timedelta, timezone

    now = datetime.now(timezone.utc)
    per_day = f"{round(settings.PRO_PRICE_UZS / settings.PRO_DAYS, -2):,.0f}".replace(",", " ")
    async with async_session_maker() as session:
        ending = (await session.execute(
            select(User).where(User.is_pro.is_(True), User.pro_expires_at > now, User.pro_expires_at <= now + timedelta(days=1))
        )).scalars().all()
        ended = (await session.execute(
            select(User).where(User.is_pro.is_(True), User.pro_expires_at <= now).with_for_update()
        )).scalars().all()
        notes = []
        for u in ending:
            body = msg("trial_ending", u.lang, per_day=per_day) if u.subscription_tier == SubscriptionTier.TRIAL else msg("pro_ending", u.lang)
            notes.append((u.tg_id, await _stats_line(session, u) + body + "\n\n" + msg("invite_alt", u.lang), referral.share_keyboard(u)))
        for u in ended:
            # Trial tugadi: 24 soatlik birinchi oy chegirmasi ("hozir qaror qil") + bepul yo'l: har do'st = yana 3 kun
            offer, kb = "", referral.share_keyboard(u)
            if u.subscription_tier == SubscriptionTier.TRIAL:
                start_offer(u)
                offer = msg("trial_offer", u.lang, price=_som(settings.OFFER_PRICE_UZS), old=_som(settings.PRO_PRICE_UZS)) + "\n\n"
                kb = _offer_keyboard(u, kb)
            text = await _stats_line(session, u) + msg("pro_ended", u.lang) + "\n\n" + offer + await referral.invite_message(session, u)
            notes.append((u.tg_id, text, kb))
            u.is_pro, u.subscription_tier = False, SubscriptionTier.FREE
        await session.commit()
    for tg_id, text, kb in notes:
        await _send(tg_id, text, kb)


async def send_transformation_reports() -> None:
    """Obuna tugashiga ~3 kun qolganda: birinchi va oxirgi skan o'rtasidagi o'zgarish."""
    from datetime import timedelta, timezone

    now = datetime.now(timezone.utc)
    async with async_session_maker() as session:
        users = (
            await session.execute(
                select(User).where(User.is_pro.is_(True), User.pro_expires_at >= now + timedelta(days=2), User.pro_expires_at < now + timedelta(days=3))
            )
        ).scalars().all()
        for u in users:
            ch = await transformation(session, u)
            if not ch:
                continue
            await _send(
                u.tg_id,
                msg("report", u.lang, days=ch["days"], bf1=ch["bf_first"], bf2=ch["bf_last"], dbf=ch["bf_change"],
                    m1=ch["match_first"], m2=ch["match_last"], dm=ch["match_change"]),
            )


CHECKIN_TEXT = {
    "uz": "📸 {d} kun o'tdi — progress rasm vaqti! Bir xil joy va yorug'likda rasm yuklang: oldingisi bilan taqqoslab, rejangizni kuchaytiraman.",
    "ru": "📸 Прошло {d} дней — время прогресс-фото! Загрузите фото в том же месте и свете: сравню с прошлым и усилю план.",
    "en": "📸 {d} days passed — progress photo time! Upload one in the same spot and light: I'll compare and strengthen your plan.",
}


async def send_checkin_reminders() -> None:
    """Oxirgi progress rasmidan CHECKIN_DAYS o'tganlarga eslatma (har foydalanuvchiga 3 kunda ko'pi bilan bir marta)."""
    from datetime import timedelta, timezone

    from sqlalchemy import func

    from app.api.v1.body import CHECKIN_DAYS
    from app.bot.keyboards import get_webapp_keyboard
    from app.db.models import ProgressPhoto

    cutoff = datetime.now(timezone.utc) - timedelta(days=CHECKIN_DAYS)
    async with async_session_maker() as session:
        due = (
            await session.execute(
                select(User.id, User.tg_id, User.lang)
                .join(ProgressPhoto, (ProgressPhoto.user_id == User.id) & (ProgressPhoto.kind == "progress"))
                .group_by(User.id)
                .having(func.max(ProgressPhoto.created_at) <= cutoff)
            )
        ).all()
    async with async_session_maker() as session:
        recent = {u.id for u in (await session.execute(select(User).where(User.id.in_([d[0] for d in due])))).scalars().all() if await idle_days(u) <= 14} if due else set()
    for uid, tg_id, lang in due:
        if uid not in recent:
            continue
        if not await get_redis().set(f"checkin:{uid}", "1", nx=True, ex=7 * 86400):  # 3 kun emas — haftada bir
            continue
        try:
            await bot.send_message(tg_id, CHECKIN_TEXT.get(lang, CHECKIN_TEXT["uz"]).format(d=CHECKIN_DAYS), reply_markup=get_webapp_keyboard(lang, "/profile#progress"))
        except TelegramAPIError as exc:
            log.warning("checkin reminder to %s failed: %s", tg_id, exc)
        await asyncio.sleep(0.05)


WEEKLY = {
    "uz": ("📊 <b>Haftalik hisobot</b>\n\n🏋️ Mashg'ulotlar: <b>{w}</b>{plan}\n✅ Bajarilgan setlar: <b>{sets}</b>\n🍽 Ovqat kiritilgan kunlar: <b>{md}/7</b>{kcal}\n🔥 Olov: <b>{streak}</b> kun{lift}\n\n🎯 Keyingi hafta: {goal}",
           " (reja: {p})", " • o'rtacha {k} kkal (me'yor {t})", "\n📈 {name}: {a} → {b} kg",
           "{p} ta mashg'ulot va har kuni ovqatni kiritish", "rejani to'liq bajarish — {p} ta mashg'ulot"),
    "ru": ("📊 <b>Итоги недели</b>\n\n🏋️ Тренировки: <b>{w}</b>{plan}\n✅ Выполнено подходов: <b>{sets}</b>\n🍽 Дни с записью еды: <b>{md}/7</b>{kcal}\n🔥 Серия: <b>{streak}</b> дн.{lift}\n\n🎯 На следующую неделю: {goal}",
           " (план: {p})", " • в среднем {k} ккал (норма {t})", "\n📈 {name}: {a} → {b} кг",
           "{p} тренировки и запись еды каждый день", "выполнить план полностью — {p} тренировки"),
    "en": ("📊 <b>Weekly report</b>\n\n🏋️ Workouts: <b>{w}</b>{plan}\n✅ Sets completed: <b>{sets}</b>\n🍽 Days with food logged: <b>{md}/7</b>{kcal}\n🔥 Streak: <b>{streak}</b> days{lift}\n\n🎯 Next week: {goal}",
           " (plan: {p})", " • avg {k} kcal (target {t})", "\n📈 {name}: {a} → {b} kg",
           "{p} workouts and log food every day", "hit the full plan — {p} workouts"),
}


async def build_weekly_report(session, u: User, now) -> str:
    """Oxirgi 7 kun: mashg'ulotlar, setlar, ovqat, olov va eng ko'p o'sgan mashq."""
    from datetime import timedelta

    from sqlalchemy import func

    from app.db.models import Exercise, MealLog, WorkoutSession

    since = now - timedelta(days=7)
    sessions = (
        await session.execute(
            select(WorkoutSession.exercises_log).where(WorkoutSession.user_id == u.id, WorkoutSession.is_completed.is_(True), WorkoutSession.created_at >= since)
        )
    ).scalars().all()
    sets = sum(1 for log in sessions for item in log or [] for st in item.get("working_sets", []) if st.get("done"))
    meal_rows = (
        await session.execute(
            select(func.date(MealLog.logged_at), func.sum(MealLog.kcal)).where(MealLog.user_id == u.id, MealLog.logged_at >= since).group_by(func.date(MealLog.logged_at))
        )
    ).all()
    # Hafta boshidagi va oxiridagi eng og'ir vazn — eng ko'p o'sgan mashq
    first, last = {}, {}
    for log in sessions:
        for item in log or []:
            ws = [st["weight"] for st in item.get("working_sets", []) if st.get("done") and st.get("weight", 0) > 0]
            if ws:
                first.setdefault(item["exercise_id"], max(ws))
                last[item["exercise_id"]] = max(ws)
    gains = sorted(((last[k] - first[k], k) for k in last), reverse=True)
    lang = u.lang if u.lang in WEEKLY else "uz"
    tpl, plan_t, kcal_t, lift_t, goal_more, goal_keep = WEEKLY[lang]
    plan_days = len((u.ai_profile or {}).get("schedule") or [])
    lift = ""
    if gains and gains[0][0] > 0:
        ex = await session.get(Exercise, gains[0][1])
        name = getattr(ex, f"name_{lang}", None) or gains[0][1] if ex else gains[0][1]
        lift = lift_t.format(name=name, a=f"{first[gains[0][1]]:g}", b=f"{last[gains[0][1]]:g}")
    target_sessions = plan_days or 3
    return tpl.format(
        w=len(sessions),
        plan=plan_t.format(p=plan_days) if plan_days else "",
        sets=sets,
        md=len(meal_rows),
        kcal=kcal_t.format(k=round(sum(r[1] for r in meal_rows) / len(meal_rows)), t=u.target_kcal) if meal_rows else "",
        streak=u.current_streak_days,
        lift=lift,
        goal=(goal_keep if len(sessions) >= target_sessions else goal_more).format(p=target_sessions),
    )


async def send_weekly_reports(tz_name: str = settings.TIMEZONE) -> None:
    in_tz = _in_tz(tz_name)
    from datetime import timezone

    from app.bot.keyboards import get_webapp_keyboard

    now = datetime.now(timezone.utc)
    async with async_session_maker() as session:
        users = (await session.execute(select(User).where(User.is_onboarded.is_(True), in_tz))).scalars().all()
        for u in users:
            u.streak_freezes_left = max(u.streak_freezes_left or 0, 1)  # har hafta kamida 1 ta muzlatish — bitta o'tkazib yuborilgan kun olovni o'chirmasin
            if await idle_days(u) > 14:  # 2 haftadan beri ochmagan odamga "0 ta mashq" hisoboti foyda emas, bezovta qiladi
                continue
            try:
                text = await build_weekly_report(session, u, now)
                try:  # hisobot "Mening haftam" kartasi bilan — ulashish tugmasi ostida (do'st havolasi)
                    from aiogram.types import BufferedInputFile

                    from app.services import cards, referral

                    jpeg = await cards.week_card(session, u)
                    await bot.send_photo(u.tg_id, BufferedInputFile(jpeg, filename="week.jpg"), caption=text[:1000], reply_markup=referral.share_keyboard(u))
                except TelegramAPIError:
                    raise
                except Exception:
                    log.exception("weekly card failed for %s", u.tg_id)
                    await bot.send_message(u.tg_id, text, reply_markup=get_webapp_keyboard(u.lang))
            except TelegramAPIError as exc:
                log.warning("weekly report to %s failed: %s", u.tg_id, exc)
            except Exception:
                log.exception("weekly report build failed for %s", u.tg_id)
            await asyncio.sleep(0.05)
        await session.commit()


LIFECYCLE = {
    "first_workout": {
        "uz": "💪 <b>Birinchi mashqni bugun boshlang!</b> Zalga bormasangiz ham bo'ladi — <b>10 daqiqalik uy mashqi</b> tayyor: jihozsiz, rasmlar bilan. Pastdagi tugmani bosing 👇",
        "ru": "💪 <b>Начните первую тренировку сегодня!</b> Можно без зала — <b>домашняя тренировка на 10 минут</b>: без инвентаря, с картинками. Жмите кнопку ниже 👇",
        "en": "💪 <b>Start your first workout today!</b> No gym needed — a <b>10-minute home workout</b> is ready: no equipment, with pictures. Tap below 👇",
    },
    "comeback": {
        "uz": "👋 {d} kundan beri mashq yo'q. Mushak tez unutmaydi — bugungi mashq tayyor, bitta mashg'ulot ritmni qaytaradi.",
        "ru": "👋 {d} дней без тренировок. Мышцы помнят — сегодняшняя тренировка готова, одна сессия вернёт ритм.",
        "en": "👋 {d} days without a workout. Muscle memory is real — today's session is ready, one workout gets your rhythm back.",
    },
}
# Bitta foydalanuvchiga kuniga ko'pi bilan bitta shunday xabar; har turi o'z oralig'i bilan (kun) — spam bo'lib bloklanmasin
LIFECYCLE_GAP = {"first_workout": 2, "comeback": 7, "invite": 5}


def pick_lifecycle(onboarded_days: float, workouts: int, idle_days: Optional[float], can_invite: bool) -> Optional[str]:
    """Qaysi xabar kerak: avval birinchi mashqqa undash, keyin qaytarish, bo'lmasa do'st taklifi."""
    if workouts == 0 and 0.8 <= onboarded_days <= 7:
        return "first_workout"
    if workouts > 0 and idle_days is not None and idle_days >= 4:
        return "comeback"
    if onboarded_days >= 2 and can_invite:
        return "invite"
    return None


async def send_lifecycle_messages(tz_name: str = settings.TIMEZONE) -> None:
    in_tz = _in_tz(tz_name)
    """Kuniga bir marta (18:00): har foydalanuvchiga holatiga mos bitta xabar (yoki hech narsa)."""
    from datetime import timezone

    from sqlalchemy import func

    from app.bot.keyboards import get_webapp_keyboard
    from app.db.models import WorkoutSession

    now = datetime.now(timezone.utc)
    async with async_session_maker() as session:
        last = dict((await session.execute(
            select(WorkoutSession.user_id, func.max(WorkoutSession.created_at)).where(WorkoutSession.is_completed.is_(True)).group_by(WorkoutSession.user_id)
        )).all())
        counts = dict((await session.execute(
            select(WorkoutSession.user_id, func.count()).where(WorkoutSession.is_completed.is_(True)).group_by(WorkoutSession.user_id)
        )).all())
        users = (await session.execute(select(User).where(User.is_onboarded.is_(True), in_tz))).scalars().all()
        plan = []
        for u in users:
            created = u.created_at if u.created_at.tzinfo else u.created_at.replace(tzinfo=timezone.utc)
            lw = last.get(u.id)
            kind = pick_lifecycle((now - created).total_seconds() / 86400, counts.get(u.id, 0),
                                  (now - lw).total_seconds() / 86400 if lw else None, (u.referral_rewards or 0) < referral.MAX_REWARDS)
            if not kind or not await may_nudge(u, active_only=kind == "invite"):
                continue
            if not await get_redis().set(f"life:{kind}:{u.id}", "1", nx=True, ex=LIFECYCLE_GAP[kind] * 86400):
                continue
            if kind == "invite":
                plan.append((u.tg_id, await referral.invite_message(session, u), referral.share_keyboard(u)))
            elif kind == "comeback":
                plan.append((u.tg_id, LIFECYCLE[kind].get(u.lang, LIFECYCLE[kind]["uz"]).format(d=int((now - lw).total_seconds() // 86400)), get_webapp_keyboard(u.lang, "/workout?quick=1")))
            else:
                plan.append((u.tg_id, LIFECYCLE[kind].get(u.lang, LIFECYCLE[kind]["uz"]), get_webapp_keyboard(u.lang, "/workout?quick=1")))
    for tg_id, text, kb in plan:
        await _send(tg_id, text, kb)


TRAIN = {
    "uz": ("💪 <b>Bugun zal kuni!</b> Mashqingiz {t} da — 1 soat qoldi. Reja tayyor:\n", "\n\nAvval 5 daqiqa razminka, keyin boshlang 👇"),
    "ru": ("💪 <b>Сегодня день тренировки!</b> Тренировка в {t} — остался 1 час. План готов:\n", "\n\nСначала 5 минут разминки, потом начинайте 👇"),
    "en": ("💪 <b>Gym day today!</b> Your workout is at {t} — 1 hour to go. Plan ready:\n", "\n\nWarm up for 5 minutes first, then start 👇"),
}


def train_due(train_time: str, schedule, local_now) -> bool:
    """Mashq vaqtidan aynan 1 soat oldinmi va o'sha kun jadvalda bormi (jadval bo'lmasa — har kuni)."""
    from datetime import timedelta

    at = local_now + timedelta(hours=1)
    return at.strftime("%H:%M") == train_time and (not schedule or at.weekday() in schedule)


async def send_train_reminders(tz_name: str, local_now) -> None:
    """Foydalanuvchi aytgan zal vaqtidan 1 soat oldin: bugungi haqiqiy reja (mashqlar, set × takror, PRO'da vazn)."""
    from datetime import timedelta

    from app.api.v1.workout import _build_plan, _completed_count
    from app.bot.keyboards import get_webapp_keyboard
    from app.core.deps import pro_active
    from app.db.models import DifficultyMode

    target = (local_now + timedelta(hours=1)).strftime("%H:%M")
    plan_msgs = []
    async with async_session_maker() as session:
        users = (await session.execute(select(User).where(
            User.is_onboarded.is_(True), _in_tz(tz_name), User.ai_profile["train_time"].astext == target))).scalars().all()
        for u in users:
            prof = u.ai_profile or {}
            if not train_due(prof.get("train_time", ""), prof.get("schedule"), local_now):
                continue
            if await idle_days(u) > 10:  # zal vaqtini aytgan, lekin 10 kundan beri yo'q — har zal kuni eslatma bezovta qiladi
                continue
            if not await get_redis().set(f"train:{u.id}:{(local_now + timedelta(hours=1)).date()}", "1", nx=True, ex=86400):
                continue
            try:
                plan = await _build_plan(session, u, DifficultyMode.MIDDLE, await _completed_count(session, u))
            except Exception:
                log.exception("train reminder plan failed for %s", u.id)
                continue
            show_kg = pro_active(u)
            lines = [f"• {e['exercise_name']} — {e['working_sets_count']}×{e['reps_range']}" + (f", {e['working_weight']:g} kg" if show_kg and e.get("working_weight") else "")
                     for e in plan["exercises"][:5]]
            head, tail = TRAIN.get(u.lang, TRAIN["uz"])
            kb = get_webapp_keyboard(u.lang, "/workout")
            done = {"uz": "✅ Bajardim (bir bosishda yozish)", "ru": "✅ Выполнил (записать в одно касание)", "en": "✅ Done (log in one tap)"}
            from aiogram.types import InlineKeyboardButton
            kb.inline_keyboard.append([InlineKeyboardButton(text=done.get(u.lang, done["uz"]), callback_data="wdone")])
            plan_msgs.append((u.tg_id, head.format(t=target) + "\n".join(lines) + tail, kb))
    for tg_id, text, kb in plan_msgs:
        await _send(tg_id, text, kb)


async def run_scheduler() -> None:
    """Har 30 soniyada: har bir foydalanuvchi vaqt zonasida mahalliy soat bo'yicha (nonushta eslatmasi Malayziyada ham 08:30 da).
    Redis NX kaliti (zona+sana+slot) bir nechta worker bo'lsa ham xabar ikki marta ketmasligini ta'minlaydi."""
    server_tz = ZoneInfo(settings.TIMEZONE)
    while True:
        try:
            now = datetime.now(server_tz)
            slot = now.strftime("%H:%M")
            # Obuna/progress — kunlik umumiy ishlar, server vaqtida
            if slot == "10:00" and await get_redis().set(f"report:{now.date()}", "1", nx=True, ex=86400):
                await send_transformation_reports()
                await send_pro_expiry_notices()
            if slot == "11:00" and await get_redis().set(f"checkin_run:{now.date()}", "1", nx=True, ex=86400):
                await send_checkin_reminders()
            if slot in ("09:00", "21:00") and await get_redis().set(f"group:{now.date()}:{slot}", "1", nx=True, ex=86400):
                from app.bot.handlers import community
                try:
                    await (community.post_daily_challenge(bot, now.date()) if slot == "09:00" else community.post_leaderboard(bot))
                except TelegramAPIError as exc:
                    log.warning("group post failed: %s", exc)
            if now.minute == 10 and await get_redis().set(f"battles:{now:%Y%m%d%H}", "1", nx=True, ex=7200):
                await finish_battles()
            if now.weekday() == 0 and slot == "10:05":
                await give_week_prizes()
            if now.minute == 5 and await get_redis().set(f"activate_run:{now:%Y%m%d%H}", "1", nx=True, ex=7200):
                await send_activation_reminders()
            for name in await _zones():
                tz = ZoneInfo(name)
                now = datetime.now(tz)
                slot = now.strftime("%H:%M")
                if now.weekday() == 6 and slot == "19:00" and await get_redis().set(f"weekly:{name}:{now.date()}", "1", nx=True, ex=86400):
                    await send_weekly_reports(name)
                if slot == "18:00" and await get_redis().set(f"life_run:{name}:{now.date()}", "1", nx=True, ex=86400):
                    await send_lifecycle_messages(name)
                await send_train_reminders(name, now)
                if slot == "22:00" and await get_redis().set(f"streak_risk:{name}:{now.date()}", "1", nx=True, ex=7200):
                    await send_streak_risk(name)
                if slot in ("08:30", "20:30") and await get_redis().set(f"nudge:{name}:{now.date()}:{slot}", "1", nx=True, ex=7200):
                    await _run_slot(slot, tz)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("scheduler tick failed")
        await asyncio.sleep(30)
