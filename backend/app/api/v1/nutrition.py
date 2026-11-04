from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user, lock_user
from app.core.ratelimit import rate_limit
from app.core.timeutil import local_day_start_utc
from app.db.models import MealLog, User
from app.services.ai_client import ai_configured
from app.services.ai_vision import analyze_food_dish, eat_out_advice_ai, fridge_recipe_ai
from app.services.local_food import local_food_result
from app.services.nutrition_targets import daily_targets
from app.services.progress import add_duel_point
from app.services.retention_engine import update_daily_streak
from app.services.shopping import FOODS, current_week, weekly_plan

router = APIRouter()

MAX_IMAGE_BYTES = 5 * 1024 * 1024


async def read_image_upload(file: UploadFile) -> BytesIO:
    """Yuklangan rasmni tekshiradi (turi, 5 MB, JPEG/PNG/WebP sehrli baytlari) va RAM'ga oladi — diskka yozilmaydi."""
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=415, detail="Only images are accepted")
    content = await file.read(MAX_IMAGE_BYTES + 1)
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image too large (max 5MB)")
    if not (content[:3] == b"\xff\xd8\xff" or content[:8] == b"\x89PNG\r\n\x1a\n" or (content[:4] == b"RIFF" and content[8:12] == b"WEBP")):
        raise HTTPException(status_code=415, detail="Only JPEG, PNG or WebP images are accepted")
    return BytesIO(content)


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

    image_io = await read_image_upload(file) if file else None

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

    meal = MealLog(
        user_id=user.id,
        dish_name=result.dish_name,
        source_type="photo_ai" if file else "manual",
        kcal=result.calories,
        protein_g=result.protein_g,
        carbs_g=result.carbs_g,
        fats_g=result.fats_g,
        ai_comment=result.coach_nutrition_tip,
    )
    db.add(meal)
    streak_info = update_daily_streak(user)
    if streak_info["status"] != "already_active":  # duelda kuniga 1 ball
        await add_duel_point(db, user)
    await db.flush()  # haqiqiy id: frontend yozuvni keyin tuzata yoki o'chira olsin

    return {"status": "success", "meal_id": meal.id, "nutrition": result.model_dump(), "streak_info": streak_info}


@router.get("/today")
async def today_meals(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Bugungi ovqatlar va KBJU yig'indisi (maqsadga nisbatan)"""
    return await _today_status(db, user)


async def _today_status(db: AsyncSession, user: User) -> dict:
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


# --- Shaxsiy haftalik xarid ro'yxati (olingan/olinmagan belgisi bilan) ---
def _pantry(user: User) -> list:
    """Shu haftada olingan mahsulotlar; yangi hafta boshlansa ro'yxat yangidan boshlanadi."""
    p = (user.ai_profile or {}).get("pantry") or {}
    return list(p.get("bought", [])) if p.get("week") == current_week() else []


@router.get("/shopping-list")
async def shopping_list(user: User = Depends(get_current_user)):
    targets = {"kcal": user.target_kcal, "protein_g": user.target_protein_g, "carbs_g": user.target_carbs_g, "fats_g": user.target_fats_g}
    if not targets["kcal"]:
        raise HTTPException(status_code=409, detail="Avval botda /start orqali bo'y, vazn va maqsadni kiriting")
    plan = weekly_plan(targets, user.region.value)
    bought = set(_pantry(user))
    for item in plan["items"]:
        item["bought"] = item["id"] in bought
    return {"status": "success", "week": current_week(), **plan}


@router.post("/shopping-list/toggle")
async def toggle_shopping_item(
    item_id: str = Query(..., max_length=20),
    bought: bool = Query(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if item_id not in FOODS:
        raise HTTPException(status_code=422, detail="Unknown item")
    user = await lock_user(db, user)
    items = set(_pantry(user))
    (items.add if bought else items.discard)(item_id)
    user.ai_profile = {**(user.ai_profile or {}), "pantry": {"week": current_week(), "bought": sorted(items)}}
    await db.commit()
    return {"status": "success", "bought": sorted(items)}


# --- Kafe/restoran: joy turi + menyu yoki istak -> nimani, qanday yeyish ---
EAT_OUT_FALLBACK = {
    "fast_food": ["Burger: ikkita kotlet, sousni kamaytiring, kartoshka fri o'rniga salat", "Lavash: go'shti ko'p, mayonezsiz, pishloqsiz"],
    "national": ["Shashlik (mol yoki tovuq) 2 six + salat, nonni yarim", "Osh: kichik porsiya, yog'li go'sht va dumbasiz, achchiq-chuchuk bilan"],
    "restaurant": ["Steyk yoki baliq + sabzavot garnir", "Sho'rva + salat; kremli souslardan qoching"],
    "cafe": ["Kapuchino yoki amerikano (shakarsiz) + tuxumli sendvich", "Desert o'rniga yogurt yoki mevali taom"],
    "pizza": ["2 bo'lak tovuqli yoki sabzavotli pitsa + salat", "Qalin xamir va qo'sh pishloqli turlardan qoching"],
    "asian": ["Tovuqli yoki mol go'shtli wok, guruchni yarim", "Sushi: losos va tuna rollari, tempura va kremli sousdan qoching"],
}


@router.post("/eat-out", dependencies=[Depends(rate_limit("eat_out", 8))])
async def eat_out(
    venue: str = Form(..., max_length=20),
    want: Optional[str] = Form(None, max_length=500),
    file: Optional[UploadFile] = File(None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Qayerdaligi va menyu/istakka qarab bugungi qolgan KBJU ga mos tavsiya (menyu rasmi RAM'da qoladi)."""
    if venue not in EAT_OUT_FALLBACK:
        raise HTTPException(status_code=422, detail="Unknown venue")
    status = await _today_status(db, user)
    remaining = {k: max(0, round(status["targets"][k] - status["totals"][k])) for k in ("kcal", "protein_g", "carbs_g", "fats_g")}
    image_io = await read_image_upload(file) if file else None
    try:
        if not ai_configured():
            raise RuntimeError("AI off")
        advice = await eat_out_advice_ai(venue, want or "", image_io, remaining, status["strategy"].get("tip"), user.lang)
        return {"status": "success", "source": "ai", "remaining": remaining, "advice": advice.model_dump()}
    except Exception:
        # AI ishlamasa ham foydalanuvchi bo'sh qolmasin: joy turiga mos tayyor andoza
        return {"status": "success", "source": "template", "remaining": remaining, "tips": EAT_OUT_FALLBACK[venue]}
    finally:
        if image_io:
            image_io.close()



# --- Ovqat yozuvini tuzatish / o'chirish (AI xato hisoblasa) ---
class MealEdit(BaseModel):
    dish_name: Optional[str] = Field(None, min_length=1, max_length=200)
    scale: Optional[float] = Field(None, ge=0.1, le=5)  # porsiya: 0.5 = yarim, 2 = ikki baravar
    kcal: Optional[int] = Field(None, ge=0, le=5000)
    protein_g: Optional[float] = Field(None, ge=0, le=500)
    carbs_g: Optional[float] = Field(None, ge=0, le=1000)
    fats_g: Optional[float] = Field(None, ge=0, le=500)


async def _own_meal(db: AsyncSession, user: User, meal_id: int) -> MealLog:
    meal = (await db.execute(select(MealLog).where(MealLog.id == meal_id, MealLog.user_id == user.id))).scalar_one_or_none()
    if not meal:
        raise HTTPException(status_code=404, detail="Meal not found")
    return meal


@router.patch("/meals/{meal_id}")
async def edit_meal(meal_id: int, body: MealEdit, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    meal = await _own_meal(db, user, meal_id)
    if body.scale:
        meal.kcal = round(meal.kcal * body.scale)
        meal.protein_g = round(meal.protein_g * body.scale, 1)
        meal.carbs_g = round(meal.carbs_g * body.scale, 1)
        meal.fats_g = round(meal.fats_g * body.scale, 1)
    for field in ("dish_name", "kcal", "protein_g", "carbs_g", "fats_g"):
        val = getattr(body, field)
        if val is not None:
            setattr(meal, field, val)
    await db.commit()
    return {"status": "success", "meal": {"id": meal.id, "dish_name": meal.dish_name, "kcal": meal.kcal, "protein_g": meal.protein_g, "carbs_g": meal.carbs_g, "fats_g": meal.fats_g}}


@router.delete("/meals/{meal_id}")
async def delete_meal(meal_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.delete(await _own_meal(db, user, meal_id))
    await db.commit()
    return {"status": "success"}
