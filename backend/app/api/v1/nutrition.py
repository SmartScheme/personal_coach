from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user, lock_user
from app.core.ratelimit import rate_limit
from app.core.timeutil import local_day_start_utc
from app.db.models import MealLog, User
from app.services.ai_client import ai_configured
from app.services.ai_vision import analyze_food_dish, fridge_recipe_ai
from app.services.local_food import local_food_result
from app.services.nutrition_targets import daily_targets
from app.services.progress import add_duel_point
from app.services.retention_engine import update_daily_streak

router = APIRouter()

MAX_IMAGE_BYTES = 5 * 1024 * 1024


@router.post("/analyze-food", dependencies=[Depends(rate_limit("food", 12))])
async def analyze_food(
    notes: Optional[str] = Query(None, max_length=500),
    file: Optional[UploadFile] = File(None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mini App ichidan ovqat rasmi yoki tavsifini yuborib KBJU olish (rasm RAM'da qoladi)"""
    user = await lock_user(db, user)
    if not file and not notes:
        raise HTTPException(status_code=422, detail="Send a photo or notes")

    image_io = None
    if file:
        if not (file.content_type or "").startswith("image/"):
            raise HTTPException(status_code=415, detail="Only images are accepted")
        content = await file.read(MAX_IMAGE_BYTES + 1)
        if len(content) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=413, detail="Image too large (max 5MB)")
        if not (content[:3] == b"\xff\xd8\xff" or content[:8] == b"\x89PNG\r\n\x1a\n" or (content[:4] == b"RIFF" and content[8:12] == b"WEBP")):
            raise HTTPException(status_code=415, detail="Only JPEG, PNG or WebP images are accepted")
        image_io = BytesIO(content)

    try:
        result = await analyze_food_dish(
            image_bytes=image_io,
            text_or_voice_input=notes,
            lang=user.lang,
            region=user.region.value,
        )
    except ValueError:
        raise HTTPException(status_code=422, detail="Taomni tanimadim. Nomini va gramm/sonini yozing, masalan: 200g tovuq, 2 ta somsa")
    except Exception:
        raise HTTPException(status_code=503, detail="AI vaqtincha ishlamayapti. Matn bilan yozib ko'ring (masalan: 200g tovuq)")
    finally:
        if image_io:
            image_io.close()

    db.add(
        MealLog(
            user_id=user.id,
            dish_name=result.dish_name,
            source_type="photo_ai" if file else "manual",
            kcal=result.calories,
            protein_g=result.protein_g,
            carbs_g=result.carbs_g,
            fats_g=result.fats_g,
            ai_comment=result.coach_nutrition_tip,
        )
    )
    streak_info = update_daily_streak(user)
    if streak_info["status"] != "already_active":  # duelda kuniga 1 ball
        await add_duel_point(db, user)

    return {"status": "success", "nutrition": result.model_dump(), "streak_info": streak_info}


@router.get("/today")
async def today_meals(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Bugungi ovqatlar va KBJU yig'indisi (maqsadga nisbatan)"""
    start = local_day_start_utc()
    meals = (
        await db.execute(
            select(MealLog)
            .where(MealLog.user_id == user.id, MealLog.logged_at >= start, MealLog.logged_at < start + timedelta(days=1))
            .order_by(MealLog.logged_at)
        )
    ).scalars().all()

    trained_today = any(datetime.fromisoformat(v) >= start for v in (user.last_muscle_train_dates or {}).values())
    plan = daily_targets(
        {"kcal": user.target_kcal, "protein_g": user.target_protein_g, "carbs_g": user.target_carbs_g, "fats_g": user.target_fats_g},
        user.archetype_id,
        trained_today,
    )
    return {
        "status": "success",
        "targets": plan["targets"],
        "strategy": plan["strategy"],
        "region": user.region.value,
        "totals": {
            "kcal": sum(m.kcal for m in meals),
            "protein_g": round(sum(m.protein_g for m in meals), 1),
            "carbs_g": round(sum(m.carbs_g for m in meals), 1),
            "fats_g": round(sum(m.fats_g for m in meals), 1),
        },
        "meals": [
            {"id": m.id, "dish_name": m.dish_name, "kcal": m.kcal, "protein_g": m.protein_g, "carbs_g": m.carbs_g, "fats_g": m.fats_g, "logged_at": m.logged_at.isoformat()}
            for m in meals
        ],
    }


@router.get("/fridge-recipe", dependencies=[Depends(rate_limit("fridge", 8))])
async def fridge_recipe(
    ingredients: str = Query(..., min_length=2, max_length=300, description="Muzlatgichdagi bor masalliqlar (masalan: 3 tuxum, tvorog)"),
    user: User = Depends(get_current_user),
):
    """Xolodilnik Rejimi: Bor mahsulotlardan 10 daqiqalik yuqori oqsilli retsept"""
    if not ai_configured():  # AI'siz: mahalliy baza + tayyor andoza
        local = local_food_result(ingredients, user.lang)
        if not local:
            raise HTTPException(status_code=422, detail="Masalliqlarni tanimadim. Masalan: 4 ta tuxum, tvorog, guruch")
        recipe = (
            f"🍳 10 daqiqalik retsept ({local.dish_name}): hammasini tavada o'rta olovda 8–10 daqiqa pishiring "
            f"(tuxumni oxirida qo'shing), tuz va ko'kat bilan. Jami: ~{local.protein_g} g oqsil, ~{local.calories} kkal."
        )
        return {"status": "success", "recipe": recipe, "macros": local.model_dump()}
    try:
        recipe = await fridge_recipe_ai(ingredients, user.lang)
    except Exception:
        raise HTTPException(status_code=503, detail="AI vaqtincha ishlamayapti")
    macros = local_food_result(ingredients, user.lang)
    return {"status": "success", "recipe": recipe, "macros": macros.model_dump() if macros else None}
