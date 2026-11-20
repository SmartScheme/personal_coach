"""Reyting va battle: haftalik ball (ovqat, mashq, faol kun), do'stlar ro'yxati, 7 kunlik 1v1 battle (do'st yoki random) va sovg'alar.

Ball jadvalda saqlanmaydi — har safar MealLog/WorkoutSession'dan hisoblanadi (bitta manba, qalbakilashtirib bo'lmaydi)."""
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, Iterable, List, Optional, Tuple
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import GymDuel, MealLog, User, WorkoutSession
from app.services.billing import grant_pro

log = logging.getLogger(__name__)

MEAL_POINTS, MEALS_PER_DAY = 5, 4  # kuniga 4 tadan ortiq ovqat ball bermaydi — spam bilan yutib bo'lmasin
WORKOUT_POINTS, WORKOUTS_PER_DAY = 30, 2
DAY_POINTS = 10  # har faol kun — muntazamlik eng qimmat
BATTLE_DAYS = 7
BATTLE_PRIZE = {"win": 3, "lose": 1, "tie": 2}  # kun PRO — yutqazgan ham quruq qolmaydi
WEEK_PRIZES = (3, 2, 1)  # haftaning TOP-3 i


def week_start(now: Optional[datetime] = None) -> datetime:
    """Joriy haftaning dushanbasi 00:00 (server zonasi), UTC'da."""
    tz = ZoneInfo(settings.TIMEZONE)
    local = (now or datetime.now(timezone.utc)).astimezone(tz)
    monday = (local - timedelta(days=local.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return monday.astimezone(timezone.utc)


async def points(db: AsyncSession, start: datetime, end: datetime, user_ids: Optional[Iterable[int]] = None) -> Dict[int, int]:
    """[start, end) oralig'idagi ball: {user_id: ball}. Faqat faol bo'lganlar qaytadi."""
    tz = settings.TIMEZONE
    ids = list(user_ids) if user_ids is not None else None
    if ids is not None and not ids:
        return {}

    def per_day(model, col):
        day = func.date(func.timezone(tz, col))
        q = select(model.user_id, day, func.count()).where(col >= start, col < end).group_by(model.user_id, day)
        if model is WorkoutSession:
            q = q.where(WorkoutSession.is_completed.is_(True))
        return q.where(model.user_id.in_(ids)) if ids is not None else q

    days: Dict[Tuple[int, object], List[int]] = {}
    for uid, d, n in (await db.execute(per_day(MealLog, MealLog.logged_at))).all():
        days.setdefault((uid, d), [0, 0])[0] = n
    for uid, d, n in (await db.execute(per_day(WorkoutSession, WorkoutSession.created_at))).all():
        days.setdefault((uid, d), [0, 0])[1] = n
    out: Dict[int, int] = {}
    for (uid, _), (meals, workouts) in days.items():
        out[uid] = out.get(uid, 0) + DAY_POINTS + min(meals, MEALS_PER_DAY) * MEAL_POINTS + min(workouts, WORKOUTS_PER_DAY) * WORKOUT_POINTS
    return out


def display_name(u: User) -> str:
    """Reytingda faqat ism + familiya bosh harfi (to'liq ism ko'rsatilmaydi)."""
    parts = (u.full_name or "").split()
    if not parts:
        return f"@{u.username}" if u.username else "—"
    second = f" {parts[1][0]}." if len(parts) > 1 and parts[1][:1].isalpha() else ""
    return (parts[0][:16] + second).strip()


async def friend_ids(db: AsyncSession, user: User) -> List[int]:
    """Do'stlar: taklif qilgan/qilingan odamlar va battle raqiblari."""
    rows = (await db.execute(select(User.id).where(or_(User.referred_by == user.id, User.id == (user.referred_by or -1))))).scalars().all()
    duels = (await db.execute(select(GymDuel.challenger_id, GymDuel.opponent_id).where(
        or_(GymDuel.challenger_id == user.id, GymDuel.opponent_id == user.id)))).all()
    ids = set(rows) | {x for d in duels for x in d}
    ids.discard(user.id)
    return sorted(ids)


async def leaderboard(db: AsyncSession, user: User, limit: int = 20) -> dict:
    start = week_start()
    end = start + timedelta(days=7)
    pts = await points(db, start, end)
    ranked = sorted(pts.items(), key=lambda kv: (-kv[1], kv[0]))
    friends = set(await friend_ids(db, user))
    show = {uid for uid, _ in ranked[:limit]} | friends | {user.id}
    users = {u.id: u for u in (await db.execute(select(User).where(User.id.in_(show)))).scalars().all()}
    pos = {uid: i + 1 for i, (uid, _) in enumerate(ranked)}

    def row(uid: int) -> dict:
        u = users.get(uid)
        return {"name": display_name(u) if u else "—", "points": pts.get(uid, 0), "rank": pos.get(uid), "me": uid == user.id}

    return {
        "ends_in_hours": max(0, int((end - datetime.now(timezone.utc)).total_seconds() // 3600)),
        "top": [row(uid) for uid, _ in ranked[:limit]],
        "friends": sorted((row(i) for i in friends | {user.id} if i in users), key=lambda r: -r["points"]),
        "me": row(user.id),
        "total": len(ranked),
        "rules": {"meal": MEAL_POINTS, "meals_per_day": MEALS_PER_DAY, "workout": WORKOUT_POINTS, "day": DAY_POINTS},
        "prizes": list(WEEK_PRIZES),
    }


# --- Battle (GymDuel jadvali: muddat 7 kun, ball jonli hisoblanadi) ---

def battle_end(d: GymDuel) -> datetime:
    return d.started_at + timedelta(days=d.duration_days)


async def active_battle(db: AsyncSession, user: User) -> Optional[GymDuel]:
    d = (await db.execute(
        select(GymDuel).where(or_(GymDuel.challenger_id == user.id, GymDuel.opponent_id == user.id), GymDuel.status == "active")
        .order_by(GymDuel.started_at.desc()).limit(1))).scalar_one_or_none()
    return d if d and datetime.now(timezone.utc) < battle_end(d) else None


async def battle_scores(db: AsyncSession, d: GymDuel) -> Tuple[int, int]:
    end = min(datetime.now(timezone.utc), battle_end(d))
    pts = await points(db, d.started_at, end, [d.challenger_id, d.opponent_id])
    return pts.get(d.challenger_id, 0), pts.get(d.opponent_id, 0)


async def battle_view(db: AsyncSession, user: User) -> Optional[dict]:
    d = await active_battle(db, user)
    if not d:
        return None
    mine_first = d.challenger_id == user.id
    other = await db.get(User, d.opponent_id if mine_first else d.challenger_id)
    a, b = await battle_scores(db, d)
    left = battle_end(d) - datetime.now(timezone.utc)
    return {
        "id": d.id,
        "my_score": a if mine_first else b,
        "opponent_score": b if mine_first else a,
        "opponent_name": display_name(other) if other else "—",
        "hours_left": int(left.total_seconds() // 3600),
    }


async def start_battle(db: AsyncSession, a: User, b: User) -> GymDuel:
    d = GymDuel(challenger_id=a.id, opponent_id=b.id, duration_days=BATTLE_DAYS, started_at=datetime.now(timezone.utc))
    db.add(d)
    await db.flush()
    return d


async def finish_battle(db: AsyncSession, d: GymDuel) -> list:
    """Battle'ni yopadi va sovg'a beradi. Xabar uchun: [(tg_id, lang, natija, mening_ball, raqib_ball, raqib_ismi, kun)]."""
    a_pts, b_pts = await battle_scores(db, d)
    d.status, d.challenger_score, d.opponent_score = "completed", a_pts, b_pts
    a, b = await db.get(User, d.challenger_id), await db.get(User, d.opponent_id)
    out = []
    for me, other, mine, theirs in ((a, b, a_pts, b_pts), (b, a, b_pts, a_pts)):
        if not me:
            continue
        kind = "tie" if mine == theirs else "win" if mine > theirs else "lose"
        days = BATTLE_PRIZE[kind] if mine > 0 else 0  # umuman faol bo'lmagan ishtirokchi sovg'a olmaydi
        if days:
            grant_pro(me, days)
        out.append((me.tg_id, me.lang, kind, mine, theirs, display_name(other) if other else "—", days))
    return out


async def due_battles(db: AsyncSession) -> List[GymDuel]:
    now = datetime.now(timezone.utc)
    rows = (await db.execute(select(GymDuel).where(GymDuel.status == "active").with_for_update(skip_locked=True))).scalars().all()
    return [d for d in rows if now >= battle_end(d)]


async def week_winners(db: AsyncSession, week_begin: datetime) -> List[Tuple[User, int, int]]:
    """Haftaning TOP-3 i: (user, ball, sovg'a kunlari)."""
    pts = await points(db, week_begin, week_begin + timedelta(days=7))
    ranked = sorted(pts.items(), key=lambda kv: (-kv[1], kv[0]))[: len(WEEK_PRIZES)]
    out = []
    for (uid, p), days in zip(ranked, WEEK_PRIZES):
        u = await db.get(User, uid)
        if u and p > 0:
            out.append((u, p, days))
    return out


TEXT = {
    "battle_found": {
        "uz": "⚔️ <b>Battle boshlandi!</b> Raqibingiz: <b>{name}</b>. 7 kun ichida kim ko'p ball yig'sa — yutadi.\nBall: ovqat yozish +5, mashq +30, har faol kun +10.\n🎁 G'olibga +3 kun PRO, raqibga +1 kun.",
        "ru": "⚔️ <b>Батл начался!</b> Соперник: <b>{name}</b>. За 7 дней побеждает тот, кто наберёт больше баллов.\nБаллы: еда +5, тренировка +30, каждый активный день +10.\n🎁 Победителю +3 дня PRO, сопернику +1 день.",
        "en": "⚔️ <b>Battle started!</b> Opponent: <b>{name}</b>. Most points in 7 days wins.\nPoints: meal +5, workout +30, each active day +10.\n🎁 Winner +3 days PRO, opponent +1 day.",
    },
    "battle_win": {"uz": "🏆 <b>Battle'ni yutdingiz!</b> {my} : {other} ({name}). Sovg'a: <b>+{days} kun PRO</b> 🎁", "ru": "🏆 <b>Вы выиграли батл!</b> {my} : {other} ({name}). Подарок: <b>+{days} дн. PRO</b> 🎁", "en": "🏆 <b>You won the battle!</b> {my} : {other} ({name}). Gift: <b>+{days} days PRO</b> 🎁"},
    "battle_lose": {"uz": "⚔️ Battle tugadi: {my} : {other} ({name}). Bu safar u yutdi — lekin ishtirok uchun <b>+{days} kun PRO</b> 🎁 Revansh?", "ru": "⚔️ Батл окончен: {my} : {other} ({name}). В этот раз победил соперник — но за участие <b>+{days} дн. PRO</b> 🎁 Реванш?", "en": "⚔️ Battle over: {my} : {other} ({name}). They won this time — but you get <b>+{days} days PRO</b> 🎁 Rematch?"},
    "battle_tie": {"uz": "🤝 Durang! {my} : {other} ({name}). Ikkalangizga <b>+{days} kun PRO</b> 🎁", "ru": "🤝 Ничья! {my} : {other} ({name}). Обоим <b>+{days} дн. PRO</b> 🎁", "en": "🤝 Tie! {my} : {other} ({name}). Both get <b>+{days} days PRO</b> 🎁"},
    "battle_idle": {"uz": "⚔️ Battle tugadi: {my} : {other} ({name}). Bu hafta ball yig'ilmadi — yangi battle'da qaytamiz? 💪", "ru": "⚔️ Батл окончен: {my} : {other} ({name}). На этой неделе баллов не было — реванш в новом батле? 💪", "en": "⚔️ Battle over: {my} : {other} ({name}). No points this week — come back in a new battle? 💪"},
    "week_prize": {"uz": "🏆 O'tgan hafta reytingda <b>{place}-o'rin</b> ({pts} ball)! Sovg'a: <b>+{days} kun PRO</b> 🎁", "ru": "🏆 На прошлой неделе вы <b>{place}-е место</b> в рейтинге ({pts} баллов)! Подарок: <b>+{days} дн. PRO</b> 🎁", "en": "🏆 Last week you were <b>#{place}</b> in the ranking ({pts} points)! Gift: <b>+{days} days PRO</b> 🎁"},
    "share_caption": {"uz": "💪 Mening natijam Iron Form AI'da! Sen ham bepul sinab ko'r 👉 {link}", "ru": "💪 Мой результат в Iron Form AI! Попробуй бесплатно 👉 {link}", "en": "💪 My result on Iron Form AI! Try it free 👉 {link}"},
    "share_hint": {"uz": "👆 Rasmni do'stlaringizga yuboring yoki storisga joylang. Havolangiz orqali kirgan har bir do'st = +3 kun PRO 🎁", "ru": "👆 Отправьте картинку друзьям или выложите в сторис. Каждый друг по вашей ссылке = +3 дня PRO 🎁", "en": "👆 Send the picture to friends or post it to your story. Every friend via your link = +3 days PRO 🎁"},
}


def text(key: str, lang: str, **kw) -> str:
    t = TEXT[key]
    return t.get(lang, t["uz"]).format(**kw)
