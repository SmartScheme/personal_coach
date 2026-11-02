from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, Any, List

from app.core.database import get_db
from app.db.models import User, DifficultyMode, AthleteTier, Exercise
from app.services.workout_engine import scale_exercise, calculate_swap_exercise_weight, TIER_DIFFICULTY_MATRIX
from app.services.heatmap import get_current_recovery_heatmap

router = APIRouter()

@router.get("/today")
async def get_today_workout(
    tg_id: int = Query(..., description="Telegram foydalanuvchi ID"),
    mode: DifficultyMode = Query(DifficultyMode.MIDDLE, description="Bugungi tanlangan rejim"),
    db: AsyncSession = Depends(get_db)
):
    """
    Bugungi kunlik mashg'ulotni Titan standarti bo'yicha qaytaradi:
    - Easy: 6 ta mashq
    - Middle: 7 ta mashq
    - Hard: 8 ta mashq
    - Survival: 10 ta mashq
    """
    stmt = select(User).where(User.tg_id == tg_id)
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    tier = user.athlete_tier
    lang = user.lang

    # Bazadagi mashqlarni olish
    ex_stmt = select(Exercise)
    ex_res = await db.execute(ex_stmt)
    all_exercises = ex_res.scalars().all()

    # Agar bazada hali mashq bo'lmasa namuna generatsiya qilish
    matrix = TIER_DIFFICULTY_MATRIX[tier][mode]
    target_count = matrix["total"]

    scaled_list = []
    for ex in all_exercises[:target_count]:
        ex_dict = {
            "id": ex.id,
            f"name_{lang}": getattr(ex, f"name_{lang}", ex.name_uz),
            "is_compound": ex.is_compound
        }
        scaled = scale_exercise(
            exercise_dict=ex_dict,
            tier=tier,
            mode=mode,
            working_weight=80.0,
            lang=lang
        )
        scaled_list.append(scaled.model_dump())

    return {
        "status": "success",
        "athlete_tier": tier.value,
        "mode_used": mode.value,
        "total_exercises": target_count,
        "target_rpe": matrix["rpe"],
        "rest_seconds": matrix["rest"],
        "exercises": scaled_list
    }


@router.get("/heatmap")
async def get_user_heatmap(
    tg_id: int = Query(...),
    db: AsyncSession = Depends(get_db)
):
    """Mushaklar tiklanish holati (0-100% Yashil/Sariq/Qizil)"""
    stmt = select(User).where(User.tg_id == tg_id)
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    heatmap = get_current_recovery_heatmap(user.muscle_fatigue_state or {})
    return {
        "status": "success",
        "streak_days": user.current_streak_days,
        "heatmap": heatmap
    }


@router.post("/swap")
async def swap_exercise(
    current_weight: float,
    current_eq: str,
    target_eq: str,
    ratio: float = 1.0
):
    """1-Tap Trenajor almashtirgich (Crowd Swap vazn konvertori)"""
    new_weight = calculate_swap_exercise_weight(
        current_weight=current_weight,
        current_equipment=current_eq,
        target_equipment=target_eq,
        weight_ratio=ratio
    )
    return {
        "status": "success",
        "recommended_weight_kg": new_weight
    }
