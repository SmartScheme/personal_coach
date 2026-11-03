from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.db.models import User, Archetype, BodyScan, UnitSystem

router = APIRouter()


@router.get("/profile")
async def get_user_profile(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Foydalanuvchi profili, tanlangan qahramoni va oxirgi Body Scan diagnostikasi"""
    arch = None
    if user.archetype_id:
        arch = (await db.execute(select(Archetype).where(Archetype.id == user.archetype_id))).scalar_one_or_none()

    last_scan = (
        await db.execute(
            select(BodyScan).where(BodyScan.user_id == user.id).order_by(BodyScan.created_at.desc()).limit(1)
        )
    ).scalar_one_or_none()

    return {
        "status": "success",
        "user": {
            "tg_id": user.tg_id,
            "full_name": user.full_name,
            "username": user.username,
            "lang": user.lang,
            "region": user.region.value,
            "unit_system": user.unit_system.value,
            "athlete_tier": user.athlete_tier.value,
            "preferred_mode": user.preferred_mode.value,
            "is_pro": user.is_pro,
            "streak_days": user.current_streak_days,
            "xp_points": user.xp_points,
            "rpg_rank": user.rpg_rank,
            "targets": {
                "kcal": user.target_kcal,
                "protein_g": user.target_protein_g,
                "carbs_g": user.target_carbs_g,
                "fats_g": user.target_fats_g,
            },
        },
        "archetype": {
            "id": arch.id if arch else None,
            "name": getattr(arch, f"name_{user.lang}", arch.name_uz) if arch else None,
            "match_pct": user.hero_match_pct,
            "target_bf_pct": arch.target_body_fat_pct if arch else None,
            "focus_muscles": arch.focus_muscles if arch else [],
        },
        "last_scan": {
            "estimated_bf_min": last_scan.estimated_bf_min,
            "estimated_bf_max": last_scan.estimated_bf_max,
            "somatotype": last_scan.somatotype,
            "lagging_muscles": last_scan.lagging_muscles,
            "posture_issues": last_scan.posture_issues,
        }
        if last_scan
        else None,
    }


@router.get("/archetypes")
async def list_archetypes(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Profil sahifasidagi qahramonlar ro'yxati (bazadan)"""
    rows = (await db.execute(select(Archetype))).scalars().all()
    return {
        "archetypes": [
            {
                "id": a.id,
                "name": getattr(a, f"name_{user.lang}", a.name_uz),
                "title": a.title_uz,
                "target_bf_pct": a.target_body_fat_pct,
                "focus_muscles": a.focus_muscles,
            }
            for a in rows
        ]
    }


@router.post("/update-settings")
async def update_settings(
    unit_system: Optional[str] = None,  # metric / imperial
    lang: Optional[str] = None,
    archetype_id: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Profil sozlamalarini (til, kg/lbs, tanlangan qahramon) yangilash"""
    if unit_system:
        user.unit_system = UnitSystem.IMPERIAL if unit_system == "imperial" else UnitSystem.METRIC
    if lang in ("uz", "ru", "en"):
        user.lang = lang
    if archetype_id:
        if not (await db.execute(select(Archetype.id).where(Archetype.id == archetype_id))).scalar_one_or_none():
            raise HTTPException(status_code=422, detail="Unknown archetype_id")
        user.archetype_id = archetype_id

    return {"status": "success", "message": "Settings updated"}
