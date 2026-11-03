import base64
from io import BytesIO
from typing import List, Optional
from pydantic import BaseModel, Field
from openai import AsyncOpenAI

from app.core.config import settings

from app.services.ai_client import ai_configured, get_ai_client as get_openai_client  # noqa: E402

# --- 1. PYDANTIC SCHEMAS FOR STRUCTURED OUTPUTS ---
class BodyScanResult(BaseModel):
    estimated_bf_min: float = Field(description="Tahminiy minimal yog' foizi, masalan 16.5")
    estimated_bf_max: float = Field(description="Tahminiy maksimal yog' foizi, masalan 18.5")
    somatotype: str = Field(description="Skinny-Fat, Athletic Base, Muscular, Endomorph, Ectomorph")
    strong_muscles: List[str] = Field(description="Yaxshi rivojlangan mushak guruhlari: biceps, quads, front_delts")
    lagging_muscles: List[str] = Field(description="Orqada qolgan mushaklar: upper_chest, rear_delts, lats, core")
    posture_issues: List[str] = Field(description="Qomat nuqsonlari: rounded_shoulders, anterior_pelvic_tilt, none")
    hero_match_score: int = Field(description="Tanlangan qahramon (masalan Toji, Baki) bilan foizdagi moslik (0-100)")
    gap_analysis: str = Field(description="Qahramon formasiga yetish uchun qaysi mushakka urg'u berish kerakligi")
    coach_diagnosis_message: str = Field(description="Tanlangan tilda (uz/ru/en) xuddi haqiqiy zal murabbiyi kabi yozilgan tahlil")
    first_coach_question: str = Field(description="Suhbatni davom ettirish uchun 1-aniq savol (jarohat va maqsad haqida)")

class FoodNutritionResult(BaseModel):
    dish_name: str = Field(description="Taom nomi (masalan: 1 porsiya To'y oshi achichuk bilan)")
    estimated_weight_g: int = Field(description="Grammdagi og'irligi")
    calories: int = Field(description="Umumiy kaloriya (kkal)")
    protein_g: float = Field(description="Oqsil (gramm)")
    carbs_g: float = Field(description="Uglevod (gramm)")
    fats_g: float = Field(description="Yog' (gramm)")
    coach_nutrition_tip: str = Field(description="Tanlangan tilda sportchi uchun qisqa maslahat")

# --- 2. RAM-ONLY BODY SCANNER (Maxfiylik Kafolatlangan) ---
async def analyze_physique_ram_only(
    image_bytes: BytesIO,
    archetype_id: str,
    archetype_focus_muscles: List[str],
    lang: str = "uz",
    height_cm: Optional[float] = None,
    weight_kg: Optional[float] = None,
) -> BodyScanResult:
    """
    Rasm fayli SSD/HDD diskka aslo yozilmaydi.
    Faqat operativ xotirada (RAM) base64 formatda AI Vision modeliga uzatiladi
    va darhol BytesIO yopiladi.
    """
    b64_image = base64.b64encode(image_bytes.getvalue()).decode("utf-8")
    image_bytes.close()  # RAM xotirani darhol tozalash

    system_prompt = f"""
You are an elite bodybuilding judge, biomechanics specialist, and personal conditioning coach.
Analyze the user's physique photo in comparison to their desired Archetype: '{archetype_id}'.
The archetype focuses especially on: {archetype_focus_muscles}.

USER STATS:
Height: {height_cm or 'Unknown'} cm, Weight: {weight_kg or 'Unknown'} kg.

STRICT LANGUAGE RULE: Respond strictly in language: '{lang}'.
- If 'uz': Use natural Uzbek gym slang ('jim leja', 'stanoviya', 'karkas', 'relyef', 'upper chest', 'orqa yelka', 'otkaz').
- Point out lagging muscles honestly and constructively.
- Calculate realistic 'hero_match_score' (usually between 30% and 65% for typical trainees).
- State exactly which muscles must be built to match the archetype.
"""

    client = get_openai_client()
    response = await client.beta.chat.completions.parse(
        model=settings.AI_VISION_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Diagnose my current physique and calculate Hero Match."},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{b64_image}",
                            "detail": "low"
                        }
                    }
                ]
            }
        ],
        response_format=BodyScanResult,
        temperature=0.4
    )

    return response.choices[0].message.parsed

# --- 3. VISION & VOICE CALORIE TRACKER (Mahalliy O'zbek Oshxonasi + Global Menyu) ---
async def _analyze_food_ai(
    image_bytes: Optional[BytesIO] = None,
    text_or_voice_input: Optional[str] = None,
    lang: str = "uz",
    region: str = "UZ"
) -> FoodNutritionResult:
    """
    O'zbekiston (palov, somsa, sho'rva) va Global (fast-food, steak, bowls, sushi)
    bo'yicha mintaqaviy kalibrlangan KBJU tahlilchisi.
    """
    system_prompt = f"""
You are an expert sports nutritionist specialized in both Central Asian (Uzbek) cuisine and International (Western, European, Asian) diet.
You accurately estimate Calories, Protein, Carbs, and Fats (KBJU).

ACTIVE USER REGION: {region}

CALIBRATION BENCHMARKS BY REGION:
1. UZBEK & CENTRAL ASIAN:
- 1 standard plate of Uzbek Plov (To'y oshi, ~350g-400g): ~750-850 kcal, ~22-26g Protein, ~85-95g Carbs, ~35-42g Fat.
- 1 Tandir Somsa (Go'shtli, ~150g): ~420 kcal, ~14g Protein, ~32g Carbs, ~26g Fat.
- 1 Bowl of Mastava / Lagman: ~550 kcal, ~20g Protein, ~60g Carbs, ~22g Fat.
- 1 Street Shawarma / Lavash (Standard): ~650-750 kcal, ~28-34g Protein, ~65g Carbs, ~28g Fat.
- 1 Bowl of Lentil soup (Yasmiq sho'rva, 300ml): ~220 kcal, ~14g Protein, ~32g Carbs, ~3g Fat.

2. GLOBAL & WESTERN:
- Double Cheeseburger + medium fries: ~850-950 kcal, ~32g Protein, ~80g Carbs, ~45g Fat.
- Grilled Chicken Breast (200g) + White Rice (200g) + Broccoli: ~480 kcal, ~52g Protein, ~56g Carbs, ~5g Fat.
- Salmon Fillet (200g) + Sweet Potato: ~520 kcal, ~42g Protein, ~38g Carbs, ~22g Fat.
- Chipotle-style Burrito Bowl with double chicken: ~750 kcal, ~58g Protein, ~65g Carbs, ~24g Fat.

LANGUAGE: Respond in '{lang}'. If 'uz', write in native Uzbek gym slang. If 'ru', Russian. If 'en', English.
"""

    messages: list = [{"role": "system", "content": system_prompt}]

    if image_bytes:
        b64_img = base64.b64encode(image_bytes.getvalue()).decode("utf-8")
        image_bytes.close()
        messages.append({
            "role": "user",
            "content": [
                {"type": "text", "text": f"Analyze this meal. Extra notes: {text_or_voice_input or 'None'}"},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{b64_img}",
                        "detail": "low"
                    }
                }
            ]
        })
    else:
        messages.append({
            "role": "user",
            "content": f"Analyze meal from user description: {text_or_voice_input}"
        })

    client = get_openai_client()
    response = await client.beta.chat.completions.parse(
        model=settings.AI_CHAT_MODEL,
        messages=messages,
        response_format=FoodNutritionResult,
        temperature=0.3
    )

    return response.choices[0].message.parsed



async def analyze_food_dish(
    image_bytes: Optional[BytesIO] = None,
    text_or_voice_input: Optional[str] = None,
    lang: str = "uz",
    region: str = "UZ",
) -> FoodNutritionResult:
    """Matn: avval mahalliy baza (aniq, bepul), tanimasa AI. Rasm: faqat AI."""
    from app.services.local_food import local_food_result  # lazy: aylana import oldini oladi

    result = await _analyze_food_inner(image_bytes, text_or_voice_input, lang, region)
    result.calories = max(0, min(int(result.calories), 5000))
    for f in ("protein_g", "carbs_g", "fats_g"):
        setattr(result, f, max(0.0, min(float(getattr(result, f)), 1000.0)))
    return result


async def _analyze_food_inner(
    image_bytes: Optional[BytesIO] = None,
    text_or_voice_input: Optional[str] = None,
    lang: str = "uz",
    region: str = "UZ",
) -> FoodNutritionResult:
    from app.services.local_food import local_food_result

    if not image_bytes:
        result = local_food_result(text_or_voice_input or "", lang, strict=ai_configured())
        if result:
            return result
        if not ai_configured():
            raise ValueError("food not recognized")
    return await _analyze_food_ai(image_bytes, text_or_voice_input, lang, region)



async def fridge_recipe_ai(ingredients: str, lang: str = "uz") -> str:
    """Bor masalliqlardan 10 daqiqalik, yuqori oqsilli aniq retsept (oddiy matn)."""
    names = {"uz": "O'zbek (zal slengi bilan)", "ru": "Russian", "en": "English"}.get(lang, "Uzbek")
    resp = await get_openai_client().chat.completions.create(
        model=settings.AI_CHAT_MODEL,
        messages=[
            {"role": "system", "content": f"You are a sports nutritionist. Reply in {names}. Give ONE practical recipe that takes at most 10 minutes, uses ONLY the listed ingredients (plus salt/oil/water), with numbered steps and a final line with approximate kcal and protein. Max 110 words."},
            {"role": "user", "content": f"Ingredients at home: {ingredients}"},
        ],
    )
    return resp.choices[0].message.content.strip()
