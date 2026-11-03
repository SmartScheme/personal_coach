from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.db.models import GymDuel, User
from app.services.progress import BOSS_EXERCISES, BOSS_XP, best_pr, boss_done_this_month, rank_info

router = APIRouter()


async def _active_duel(db: AsyncSession, user: User):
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
    if duel and datetime.now(timezone.utc) >= duel.started_at + timedelta(days=duel.duration_days):
        duel.status = "completed"  # muddati tugagan duel yopiladi
        return None
    return duel


@router.get("/status")
async def get_arena_status(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """RPG daraja, faol duel, oylik Boss Fight va eng yaxshi PR."""
    duel = await _active_duel(db, user)
    duel_data = None
    if duel:
        is_challenger = duel.challenger_id == user.id
        other_id = duel.opponent_id if is_challenger else duel.challenger_id
        other = (await db.execute(select(User).where(User.id == other_id))).scalar_one()
        elapsed = (datetime.now(timezone.utc) - duel.started_at).days
        duel_data = {
            "duel_id": duel.id,
            "my_score": duel.challenger_score if is_challenger else duel.opponent_score,
            "opponent_score": duel.opponent_score if is_challenger else duel.challenger_score,
            "opponent_name": f"@{other.username}" if other.username else other.full_name or "Raqib",
            "days_left": max(0, duel.duration_days - elapsed),
        }

    return {
        "status": "success",
        "rank": rank_info(user.xp_points),
        "current_streak": user.current_streak_days,
        "active_duel": duel_data,
        "invite_link": f"https://t.me/{settings.BOT_USERNAME}?start=duel_{user.tg_id}",
        "boss_fight": {
            "title": "Oylik Boss Fight",
            "challenge": f"Survival rejimida {BOSS_EXERCISES} ta mashqni to'liq yakunlang (har mashqda kamida 1 set).",
            "reward_xp": BOSS_XP,
            "done": await boss_done_this_month(db, user),
        },
        "best_pr": await best_pr(db, user),
    }


@router.post("/duel/create")
async def create_gym_duel(
    opponent_username: str = Query(..., min_length=3, max_length=64),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Do'sti bilan 30 kunlik 1v1 Gym Bro duel ochish (bir vaqtda bitta faol duel)"""
    if await _active_duel(db, user):
        raise HTTPException(status_code=409, detail="Sizda faol duel bor")

    clean_user = opponent_username.replace("@", "").strip()
    opponent = (await db.execute(select(User).where(User.username == clean_user))).scalar_one_or_none()
    link = f"https://t.me/{settings.BOT_USERNAME}?start=duel_{user.tg_id}"

    if not opponent:
        # Do'st hali botga kirmagan: havola orqali kirsa duel avtomat ochiladi
        return {"status": "pending_invite", "invite_link": link}
    if opponent.id == user.id:
        raise HTTPException(status_code=422, detail="O'zingiz bilan duel qilib bo'lmaydi")
    if await _active_duel(db, opponent):
        raise HTTPException(status_code=409, detail="Raqibning faol dueli bor")

    db.add(GymDuel(challenger_id=user.id, opponent_id=opponent.id, duration_days=30, status="active"))
    return {"status": "active", "opponent": f"@{clean_user}"}
