from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
from typing import Dict, Any, List

from app.core.database import get_db
from app.db.models import User, GymDuel

router = APIRouter()

@router.get("/status")
async def get_arena_status(
    tg_id: int = Query(...),
    db: AsyncSession = Depends(get_db)
):
    """Foydalanuvchining faol duellari, RPG Rank va oylik Boss Fight ma'lumotlari"""
    stmt = select(User).where(User.tg_id == tg_id)
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Faol duelni tekshirish
    duel_stmt = select(GymDuel).where(
        ((GymDuel.challenger_id == user.id) | (GymDuel.opponent_id == user.id)) &
        (GymDuel.status == "active")
    )
    duel_res = await db.execute(duel_stmt)
    active_duel = duel_res.scalar_one_or_none()

    duel_data = None
    if active_duel:
        is_challenger = active_duel.challenger_id == user.id
        duel_data = {
            "duel_id": active_duel.id,
            "my_score": active_duel.challenger_score if is_challenger else active_duel.opponent_score,
            "opponent_score": active_duel.opponent_score if is_challenger else active_duel.challenger_score,
            "days_left": active_duel.duration_days,
            "status": active_duel.status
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
            "unlock_title": "Titan Beast (Rank A)"
        }
    }


@router.post("/duel/create")
async def create_gym_duel(
    challenger_tg_id: int = Query(...),
    opponent_username: str = Query(...),
    db: AsyncSession = Depends(get_db)
):
    """Do'sti bilan 30 kunlik 1v1 Gym Bro duel ochish"""
    c_stmt = select(User).where(User.tg_id == challenger_tg_id)
    c_res = await db.execute(c_stmt)
    challenger = c_res.scalar_one_or_none()

    if not challenger:
        raise HTTPException(status_code=404, detail="Challenger not found")

    clean_user = opponent_username.replace("@", "").strip()
    o_stmt = select(User).where(User.username == clean_user)
    o_res = await db.execute(o_stmt)
    opponent = o_res.scalar_one_or_none()

    if not opponent:
        # Do'st hali botga kirmagan bo'lsa, unga yuboriladigan taklif ssilkasi
        invite_link = f"https://t.me/your_bot?start=duel_{challenger.tg_id}"
        return {
            "status": "pending_invite",
            "message_uz": f"Do'stingiz @{clean_user} hali botga kirmagan. Unga ushbu ssilkani yuboring:",
            "invite_link": invite_link
        }

    new_duel = GymDuel(
        challenger_id=challenger.id,
        opponent_id=opponent.id,
        duration_days=30,
        status="active"
    )
    db.add(new_duel)
    await db.commit()

    return {
        "status": "active",
        "message_uz": f"30 kunlik 1v1 Duel ochildi! @{clean_user} bilan bellashuv boshlandi!"
    }


@router.get("/story-card")
async def generate_pr_story_card(
    tg_id: int = Query(...),
    exercise_name: str = Query("Jim Leja"),
    pr_weight: float = Query(100.0),
    db: AsyncSession = Depends(get_db)
):
    """
    Instagram / Telegram Story uchun Spotify Wrapped uslubidagi
    Qora-Oltin rangli PR (Shaxsiy Rekord) kartochka ma'lumotlari.
    """
    stmt = select(User).where(User.tg_id == tg_id)
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    lang = user.lang if user else "uz"
    archetype = user.archetype_id.upper() if user and user.archetype_id else "TITAN"

    return {
        "status": "success",
        "card_data": {
            "title": "NEW PERSONAL RECORD (PR)",
            "user_name": user.full_name if user else "Iron Warrior",
            "archetype": archetype,
            "exercise": exercise_name,
            "weight": f"{pr_weight} kg",
            "achievement_badge": "🔥 TITAN CLUB",
            "streak": f"{user.current_streak_days if user else 1} Days Active",
            "branding": "Peak AI Fitness Coach • TMA"
        }
    }
