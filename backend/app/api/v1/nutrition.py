from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from io import BytesIO

from app.core.database import get_db
from app.db.models import User, MealLog
from app.services.ai_vision import analyze_food_dish
from app.services.retention_engine import update_daily_streak

router = APIRouter()

@router.post("/analyze-food")
async def analyze_food(
    tg_id: int = Query(...),
    notes: str = Query(None),
    file: UploadFile = File(None),
    db: AsyncSession = Depends(get_db)
):
    """Mini App ichidan ovqat rasmi yoki tavsifini yuborib KBJU olish"""
    stmt = select(User).where(User.tg_id == tg_id)
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    image_io = None
    if file:
        content = await file.read()
        image_io = BytesIO(content)

    result = await analyze_food_dish(
        image_bytes=image_io,
        text_or_voice_input=notes,
        lang=user.lang,
        region=user.region.value
    )

    # Bazaga yozish
    log = MealLog(
        user_id=user.id,
        dish_name=result.dish_name,
        source_type="photo_ai" if file else "manual",
        kcal=result.calories,
        protein_g=result.protein_g,
        carbs_g=result.carbs_g,
        fats_g=result.fats_g,
        ai_comment=result.coach_nutrition_tip
    )
    db.add(log)
    streak_info = update_daily_streak(user)
    await db.commit()

    return {
        "status": "success",
        "nutrition": result.model_dump(),
        "streak_info": streak_info
    }


@router.get("/fridge-recipe")
async def fridge_recipe(
    tg_id: int = Query(...),
    ingredients: str = Query(..., description="Muzlatgichdagi bor masalliqlar (masalan: 3 tuxum, tvorog)"),
    db: AsyncSession = Depends(get_db)
):
    """Xolodilnik Rejimi: Bor mahsulotlardan 10 daqiqalik yuqori oqsilli retsept"""
    stmt = select(User).where(User.tg_id == tg_id)
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    lang = user.lang if user else "uz"
    # Aniq retsept tahlili
    nutrition = await analyze_food_dish(
        text_or_voice_input=f"Create a quick healthy gym recipe using only: {ingredients}",
        lang=lang,
        region=user.region.value if user else "UZ"
    )

    return {
        "status": "success",
        "recipe": nutrition.coach_nutrition_tip,
        "macros": nutrition.model_dump()
    }
