from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.db.models import GymDuel, User

router = APIRouter()


@router.get("/status")
async def get_arena_status(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Foydalanuvchining faol duellari, RPG Rank va oylik Boss Fight ma'lumotlari"""
    active_duel = (
        await db.execute(
            select(GymDuel)
            .where(
                ((GymDuel.challenger_id == user.id) | (GymDuel.opponent_id == user.id)) & (GymDuel.status == "active")
            )
            .order_by(GymDuel.started_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    duel_data = None
    if active_duel:
        is_challenger = active_duel.challenger_id == user.id
        elapsed = (datetime.now(timezone.utc) - active_duel.started_at).days
        duel_data = {
            "duel_id": active_duel.id,
            "my_score": active_duel.challenger_score if is_challenger else active_duel.opponent_score,
            "opponent_score": active_duel.opponent_score if is_challenger else active_duel.challenger_score,
            "days_left": max(0, active_duel.duration_days - elapsed),
            "status": active_duel.status,
        }

    return {
        "status": "success",
        "rpg_rank": user.rpg_rank,
        "xp_points": user.xp_points,
        "current_streak": user.current_streak_days,
        "active_duel": duel_data,
        "boss_fight": {
            "boss_name": f"{user.archetype_id.upper() if user.archetype_id else 'TITAN'} PROVING GROUND",
            "required_challenge": "Survival rejimida 10 ta mashqni 60 daqiqada yakunlash + Jim leja shaxsiy rekord",
            "reward_xp": 500,
            "unlock_title": "Titan Beast (Rank A)",
        },
    }


@router.post("/duel/create")
async def create_gym_duel(
    opponent_username: str = Query(..., min_length=3, max_length=64),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Do'sti bilan 30 kunlik 1v1 Gym Bro duel ochish"""
    clean_user = opponent_username.replace("@", "").strip()
    opponent = (await db.execute(select(User).where(User.username == clean_user))).scalar_one_or_none()

    if not opponent:
        # Do'st hali botga kirmagan bo'lsa, unga yuboriladigan taklif ssilkasi
        return {
            "status": "pending_invite",
            "message_uz": f"Do'stingiz @{clean_user} hali botga kirmagan. Unga ushbu ssilkani yuboring:",
            "invite_link": f"https://t.me/{settings.BOT_USERNAME}?start=duel_{user.tg_id}",
        }
    if opponent.id == user.id:
        raise HTTPException(status_code=422, detail="Cannot duel yourself")

    db.add(GymDuel(challenger_id=user.id, opponent_id=opponent.id, duration_days=30, status="active"))
    return {
        "status": "active",
        "message_uz": f"30 kunlik 1v1 Duel ochildi! @{clean_user} bilan bellashuv boshlandi!",
    }


@router.get("/story-card")
async def generate_pr_story_card(
    exercise_name: str = Query("Jim Leja", max_length=80),
    pr_weight: float = Query(100.0, gt=0, le=1000),
    user: User = Depends(get_current_user),
):
    """Instagram / Telegram Story uchun Qora-Oltin rangli PR (Shaxsiy Rekord) kartochka ma'lumotlari."""
    return {
        "status": "success",
        "card_data": {
            "title": "NEW PERSONAL RECORD (PR)",
            "user_name": user.full_name or "Iron Warrior",
            "archetype": user.archetype_id.upper() if user.archetype_id else "TITAN",
            "exercise": exercise_name,
            "weight": f"{pr_weight} kg",
            "achievement_badge": "🔥 TITAN CLUB",
            "streak": f"{user.current_streak_days} Days Active",
            "branding": "Peak AI Fitness Coach • TMA",
        },
    }
