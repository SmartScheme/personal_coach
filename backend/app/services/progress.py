from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.timeutil import local_month_start_utc
from app.db.models import DifficultyMode, Exercise, GymDuel, User, WorkoutSession

RANKS = [(0, "Novice"), (100, "Warrior"), (500, "Elite"), (1500, "Titan"), (4000, "Legend")]
BOSS_XP = 500


def boss_target(user: User) -> int:
    """Boss Fight: foydalanuvchi darajasidagi Survival rejimining to'liq mashq soni (Rookie 7, Warrior 8, Titan 10)."""
    from app.services.workout_engine import TIER_DIFFICULTY_MATRIX

    return TIER_DIFFICULTY_MATRIX[user.athlete_tier][DifficultyMode.SURVIVAL]["total"]


def rank_info(xp: int) -> dict:
    idx = max(i for i, (need, _) in enumerate(RANKS) if xp >= need)
    nxt = RANKS[idx + 1] if idx + 1 < len(RANKS) else None
    return {
        "rank": RANKS[idx][1],
        "xp": xp,
        "next_rank": nxt[1] if nxt else None,
        "next_rank_xp": nxt[0] if nxt else None,
    }


async def boss_done_this_month(db: AsyncSession, user: User) -> bool:
    """Boss Fight: shu oyda Survival rejimida 10 ta mashqli to'liq seans bajarilganmi."""
    month_start = local_month_start_utc(user)
    stmt = select(func.count()).select_from(WorkoutSession).where(
        WorkoutSession.user_id == user.id,
        WorkoutSession.is_completed.is_(True),
        WorkoutSession.mode_used == DifficultyMode.SURVIVAL,
        WorkoutSession.total_exercises >= boss_target(user),
        WorkoutSession.created_at >= month_start,
    )
    return (await db.execute(stmt)).scalar_one() > 0


async def best_pr(db: AsyncSession, user: User) -> Optional[dict]:
    """Bajarilgan setlar ichidan eng og'ir vazn (oxirgi 200 seans)."""
    logs = (
        await db.execute(
            select(WorkoutSession.exercises_log)
            .where(WorkoutSession.user_id == user.id, WorkoutSession.is_completed.is_(True))
            .order_by(WorkoutSession.created_at.desc())
            .limit(200)
        )
    ).scalars().all()
    best: dict = {}
    for log in logs:
        for item in log or []:
            for s in item.get("working_sets", []):
                if s.get("done") and s.get("reps", 0) > 0 and s.get("weight", 0) > 0:
                    best[item["exercise_id"]] = max(best.get(item["exercise_id"], 0), s["weight"])
    if not best:
        return None
    ex_id = max(best, key=best.get)
    ex = (await db.execute(select(Exercise).where(Exercise.id == ex_id))).scalar_one_or_none()
    name = getattr(ex, f"name_{user.lang}", ex.name_uz) if ex else ex_id
    return {"exercise_id": ex_id, "exercise": name, "weight": best[ex_id]}


async def expire_duels(db: AsyncSession) -> None:
    """Muddati tugagan faol duellarni yopadi (ball qo'shish va yangi duel ochishdan oldin chaqiriladi)."""
    now = datetime.now(timezone.utc)
    for d in (await db.execute(select(GymDuel).where(GymDuel.status == "active"))).scalars().all():
        if now >= d.started_at + timedelta(days=d.duration_days):
            d.status = "completed"
    await db.flush()


async def add_duel_point(db: AsyncSession, user: User) -> None:
    """Faol duel bo'lsa, bugungi birinchi faollik uchun +1 ball."""
    await expire_duels(db)
    duel = (
        await db.execute(
            select(GymDuel)
            .where(
                ((GymDuel.challenger_id == user.id) | (GymDuel.opponent_id == user.id)) & (GymDuel.status == "active")
            )
            .order_by(GymDuel.started_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if not duel:
        return
    col = GymDuel.challenger_score if duel.challenger_id == user.id else GymDuel.opponent_score
    await db.execute(update(GymDuel).where(GymDuel.id == duel.id).values({col.key: col + 1}))  # atomik: yo'qolgan yangilanish yo'q


AVATAR_LABELS = ["Dehydrated", "Skinny", "Fit", "Pumped", "Titan"]


def avatar_for(streak_days: int, protein_pct_today: float, days_since_workout: Optional[int]) -> dict:
    """Virtual Avatar (Tamagotchi): olov, oqsil va mashq muntazamligi bo'yicha 1-5 daraja."""
    score = min(streak_days, 14) / 14 * 40 + min(protein_pct_today, 100) / 100 * 30
    if days_since_workout is not None:
        score += 30 if days_since_workout <= 1 else 20 if days_since_workout <= 2 else 10 if days_since_workout <= 4 else 0
    level = max(1, min(5, -(-round(score) // 20)))  # ceil(score/20)
    return {"level": level, "label": AVATAR_LABELS[level - 1], "score": round(score)}


async def transformation(db: AsyncSession, user: User) -> Optional[dict]:
    """Birinchi va oxirgi Body Scan farqi (rasm saqlanmaydi, faqat o'lchovlar)."""
    from app.db.models import BodyScan

    scans = (
        await db.execute(select(BodyScan).where(BodyScan.user_id == user.id).order_by(BodyScan.created_at))
    ).scalars().all()
    if len(scans) < 2:
        return None
    first, last = scans[0], scans[-1]
    mid = lambda s: round((s.estimated_bf_min + s.estimated_bf_max) / 2, 1)
    return {
        "days": (last.created_at - first.created_at).days,
        "bf_first": mid(first),
        "bf_last": mid(last),
        "bf_change": round(mid(last) - mid(first), 1),
        "match_first": first.hero_match_pct,
        "match_last": last.hero_match_pct,
        "match_change": last.hero_match_pct - first.hero_match_pct,
    }
