import base64
from io import BytesIO
from typing import List, Optional
from pydantic import BaseModel, Field
from openai import AsyncOpenAI

from app.core.config import settings

from app.services.ai_client import ai_configured, get_ai_client as get_openai_client  # noqa: E402

# --- 1. PYDANTIC SCHEMAS FOR STRUCTURED OUTPUTS ---
MUSCLE_KEYS = ("chest", "upper_chest", "lats", "traps", "lower_back", "front_delts", "side_delts", "rear_delts",
               "biceps", "triceps", "forearms", "quads", "hamstrings", "calves", "abs")


class BodyScanResult(BaseModel):
    # Avval ko'rganini yozadi, keyin raqam beradi — shunda foiz rasmga bog'liq bo'ladi, shablonga emas
    body_visible: bool = Field(description="True only if a real person's torso is clearly visible in the photo")
    visual_evidence: str = Field(description="English, concrete: ab outline, vascularity, waist vs shoulders, fat on lower back/chest, muscle separation, lighting")
    muscularity: int = Field(description="Muscle mass/development 1-10 (1 untrained, 5 trains ~1 year, 8 advanced, 10 elite bodybuilder)")
    estimated_bf_min: float = Field(description="Lower bound of body fat percent derived from the evidence")
    estimated_bf_max: float = Field(description="Upper bound of body fat percent derived from the evidence")
    somatotype: str = Field(description="One of: Skinny-Fat, Athletic Base, Muscular, Endomorph, Ectomorph")
    strong_muscles: List[str] = Field(description="Well developed muscle keys")
    lagging_muscles: List[str] = Field(description="Lagging muscle keys")
    posture_issues: List[str] = Field(description="rounded_shoulders, anterior_pelvic_tilt, forward_head, none")
    hero_match_score: int = Field(description="Ignored: computed by the server")
    gap_analysis: str = Field(description="Which muscles to build to reach the target physique")
    coach_diagnosis_message: str = Field(description="Diagnosis written like a real gym coach, in the requested language")
    first_coach_question: str = Field(description="One concrete follow-up question")


# Maqsad tana uchun kerakli mushak darajasi (1-10); yog' maqsadi bazadagi target_body_fat_pct dan olinadi
MUSCULARITY_NEED = {"guts_berserk": 9, "cbum_classic": 9, "baki_hanma": 8, "toji_fushiguro": 7,
                    "fight_club": 6, "athletic_hourglass": 6, "toned_lean": 5}


def hero_match(bf_mid: float, muscularity: int, target_bf: Optional[float], need: int) -> int:
    """Moslik foizi rasmdagi haqiqiy ko'rsatkichlardan: yog' farqi va mushak yetishmasligi uchun jarima."""
    bf_pen = min(55.0, abs(bf_mid - target_bf) * 3.5) if target_bf else 0.0
    muscle_pen = max(0, need - muscularity) * 7.0
    return int(round(max(5.0, min(98.0, 100.0 - bf_pen - muscle_pen))))


def _sanitize_scan(res: BodyScanResult, target_bf: Optional[float], need: int) -> BodyScanResult:
    lo, hi = sorted((float(res.estimated_bf_min), float(res.estimated_bf_max)))
    lo, hi = max(3.0, min(lo, 55.0)), max(4.0, min(hi, 60.0))
    if hi - lo < 1.5:  # rasmdan aniqroq bo'lishi mumkin emas — kamida ±0.75
        mid = (lo + hi) / 2
        lo, hi = round(mid - 1.0, 1), round(mid + 1.0, 1)
    res.estimated_bf_min, res.estimated_bf_max = round(lo, 1), round(hi, 1)
    res.muscularity = max(1, min(10, int(res.muscularity)))
    res.strong_muscles = [m for m in dict.fromkeys(res.strong_muscles) if m in MUSCLE_KEYS][:4]
    res.lagging_muscles = [m for m in dict.fromkeys(res.lagging_muscles) if m in MUSCLE_KEYS and m not in res.strong_muscles][:4]
    res.hero_match_score = hero_match((lo + hi) / 2, res.muscularity, target_bf, need)
    return res


class FoodItem(BaseModel):
    name: str = Field(description="Component name in the user's language")
    grams: int = Field(description="Estimated cooked weight in grams")
    kcal: int
    protein_g: float
    carbs_g: float
    fats_g: float


class FoodNutritionResult(BaseModel):
    is_food: bool = Field(default=True, description="False if the photo/text contains no food or drink")
    items: List[FoodItem] = Field(default_factory=list, description="Every visible component separately (main, side, sauce, bread, drink)")
    dish_name: str = Field(description="Short name of the whole meal in the user's language")
    estimated_weight_g: int = Field(description="Total grams")
    calories: int = Field(description="Total kcal")
    protein_g: float
    carbs_g: float
    fats_g: float
    coach_nutrition_tip: str = Field(description="One short practical tip for an athlete, in the user's language")


def _sum_items(res: FoodNutritionResult) -> FoodNutritionResult:
    """Jami — komponentlar yig'indisi (model jamini noto'g'ri qo'shsa ham). Kaloriya makrolarga mos bo'lishi shart."""
    items = [i for i in res.items if i.grams > 0][:12]
    if items:
        res.items = items
        res.estimated_weight_g = sum(i.grams for i in items)
        res.protein_g = round(sum(i.protein_g for i in items), 1)
        res.carbs_g = round(sum(i.carbs_g for i in items), 1)
        res.fats_g = round(sum(i.fats_g for i in items), 1)
        res.calories = int(round(sum(i.kcal for i in items)))
    macro_kcal = res.protein_g * 4 + res.carbs_g * 4 + res.fats_g * 9
    if macro_kcal > 0 and not 0.8 <= res.calories / max(macro_kcal, 1) <= 1.25:
        res.calories = int(round(macro_kcal))  # alkogol/tola chetlanishi bundan kichik — kattasi xato
    return res


# --- 2. RAM-ONLY BODY SCANNER (Maxfiylik Kafolatlangan) ---
BF_REFERENCE = """BODY FAT VISUAL REFERENCE (men; women add ~7-9 points):
- 6-8%: deep ab separation, striations, veins over abdomen.
- 10-12%: clear six-pack, visible obliques, some veins on arms.
- 13-15%: upper abs visible, lower abs faint, waist tight.
- 16-19%: abs only outlined in good light, soft lower belly, no obliques.
- 20-24%: no abs, smooth torso, small love handles.
- 25-30%: belly protrudes, chest fat, clear love handles.
- 30%+: large round belly, fat folds on back and sides."""


async def analyze_physique_ram_only(
    image_bytes: BytesIO,
    archetype_id: str,
    archetype_focus_muscles: List[str],
    lang: str = "uz",
    height_cm: Optional[float] = None,
    weight_kg: Optional[float] = None,
    archetype_key: Optional[str] = None,
    target_bf_pct: Optional[float] = None,
    sex: str = "male",
) -> BodyScanResult:
    """Rasm diskka yozilmaydi: RAM'dan modelga yuboriladi. body_visible=False bo'lsa ValueError."""
    b64_image = base64.b64encode(image_bytes.getvalue()).decode("utf-8")
    image_bytes.close()  # RAM xotirani darhol tozalash
    names = {"uz": "Uzbek", "ru": "Russian", "en": "English"}.get(lang, "Uzbek")
    bmi = f"{weight_kg / (height_cm / 100) ** 2:.1f}" if height_cm and weight_kg else "unknown"

    system_prompt = f"""You are an experienced physique judge and coach. Estimate THIS person's body composition from THIS photo only.
Sex: {sex}. Height: {height_cm or 'unknown'} cm, weight: {weight_kg or 'unknown'} kg, BMI {bmi} (BMI cannot tell fat from muscle; use it only as a sanity check).

{BF_REFERENCE}

METHOD: first fill visual_evidence with what you actually see, then choose the band from the reference that matches that evidence.
Do not default to a typical value: a lean person and an overweight person must get clearly different numbers. Range width 1.5-4 points.
If no person's torso is visible (object, food, face only, fully clothed), set body_visible=false.
Muscle keys allowed: {list(MUSCLE_KEYS)}.
Target physique: '{archetype_id}' (focus: {archetype_focus_muscles}). Explain the gap honestly.
Write gap_analysis, coach_diagnosis_message and first_coach_question in {names}{" using natural Uzbek gym words" if lang == "uz" else ""}. Never identify the person."""

    client = get_openai_client()
    response = await client.beta.chat.completions.parse(
        model=settings.AI_VISION_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Analyze my physique."},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_image}", "detail": "high"}},
                ],
            },
        ],
        response_format=BodyScanResult,
        temperature=0.2,
    )
    res = response.choices[0].message.parsed
    if res is None or not res.body_visible:
        raise ValueError("no physique visible")
    return _sanitize_scan(res, target_bf_pct, MUSCULARITY_NEED.get(archetype_key or "", 7))

# --- 3. VISION & VOICE CALORIE TRACKER (har qanday oshxona: o'zbek, yevropa, osiyo, fast-food...) ---
FOOD_SYSTEM = """You are a registered sports dietitian who estimates meals from photos and descriptions for users worldwide.
Recognize ANY cuisine (Central Asian, Russian, Turkish, Arabic, Indian, Chinese, Japanese, Korean, European, American, Latin, fast food, packaged snacks, drinks, desserts).

METHOD:
1. List every component separately (main, side, sauce/oil, bread, drink). Hidden oil/butter in fried or pilaf-type dishes counts as its own item.
2. Estimate grams from visual cues: a dinner plate is ~26 cm, a bowl ~15 cm, a fork ~19 cm, a hand ~18 cm, a can 330 ml. If the user gives grams or counts, use them exactly.
3. Use standard composition tables (USDA / national tables) per 100 g for the cooked state and scale to grams.
4. kcal must match 4*protein + 4*carbs + 9*fat within ~10%.
Reference portions: Uzbek plov 350 g ~ 800 kcal; meat somsa 150 g ~ 420 kcal; Big Mac 215 g ~ 550 kcal; 150 g cooked white rice ~ 195 kcal; 100 g grilled chicken breast ~ 165 kcal.
If there is no food or drink, set is_food=false and leave items empty.
Write dish_name, item names and coach_nutrition_tip in {lang_name}."""


def _food_jpeg(image_bytes: BytesIO) -> str:
    """PNG/WebP/HEIC-dan konvertatsiya va telefon burilishini to'g'rilash: model aniq JPEG oladi."""
    from app.services.photos import normalize_jpeg  # lazy: Pillow faqat rasm kelganda

    raw = image_bytes.getvalue()
    try:
        raw = normalize_jpeg(raw, 1280)
    except Exception:
        pass
    return base64.b64encode(raw).decode("utf-8")


async def _analyze_food_ai(
    image_bytes: Optional[BytesIO] = None,
    text_or_voice_input: Optional[str] = None,
    lang: str = "uz",
    region: str = "UZ",
) -> FoodNutritionResult:
    lang_name = {"uz": "Uzbek", "ru": "Russian", "en": "English"}.get(lang, "Uzbek")
    messages: list = [{"role": "system", "content": FOOD_SYSTEM.format(lang_name=lang_name) + f"\nUser country code (hint only): {region}."}]
    if image_bytes:
        b64_img = _food_jpeg(image_bytes)
        image_bytes.close()
        messages.append({
            "role": "user",
            "content": [
                {"type": "text", "text": f"Analyze this meal. User notes: {text_or_voice_input or 'none'}"},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}", "detail": "high"}},
            ],
        })
    else:
        messages.append({"role": "user", "content": f"Analyze this meal description: {text_or_voice_input}"})

    response = await get_openai_client().beta.chat.completions.parse(
        model=settings.AI_VISION_MODEL if image_bytes else settings.AI_CHAT_MODEL,
        messages=messages,
        response_format=FoodNutritionResult,
        temperature=0.1,
    )
    res = response.choices[0].message.parsed
    if res is None or not res.is_food:
        raise ValueError("food not recognized")
    return _sum_items(res)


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


# --- 5. KAFE/RESTORAN: QAYERDA VA NIMA YEYISH (qolgan KBJU ga qarab) ---
class EatOutPick(BaseModel):
    dish: str = Field(description="Menyudagi aniq taom nomi")
    how: str = Field(description="Qanday buyurtma qilish: porsiya, nimani almashtirish/olib tashlash")
    kcal: int = Field(description="Taxminiy kaloriya")
    protein_g: int = Field(description="Taxminiy oqsil, gramm")


class EatOutAdvice(BaseModel):
    picks: List[EatOutPick] = Field(description="1-3 ta eng yaxshi tanlov, eng yaxshisi birinchi")
    avoid: List[str] = Field(description="1-3 ta qochish kerak bo'lgan narsa, qisqa")
    drink: str = Field(description="Ichimlik tavsiyasi, qisqa")
    summary: str = Field(description="1 gap: nega aynan shu tanlov")


VENUES = {
    "fast_food": "fast food (burgers, fries, lavash/shawarma, hot dogs)",
    "national": "Uzbek/Central Asian teahouse or national cuisine (plov, shashlik, lagman, somsa, manti, shurpa)",
    "restaurant": "sit-down restaurant (steak, fish, salads, pasta, soups)",
    "cafe": "coffee shop / cafe (coffee drinks, pastries, sandwiches, desserts)",
    "pizza": "pizza / Italian",
    "asian": "Asian (sushi, wok, noodles, ramen)",
}


async def eat_out_advice_ai(
    venue: str, want: str, image: Optional[BytesIO], remaining: dict, strategy: Optional[str], lang: str = "uz"
) -> EatOutAdvice:
    """Joy turi + menyu/istak (+ ixtiyoriy menyu rasmi, RAM'da) -> bugungi qolgan KBJU ga mos aniq tanlov."""
    names = {"uz": "Uzbek", "ru": "Russian", "en": "English"}.get(lang, "Uzbek")
    system = (
        f"You are a practical sports nutritionist. The user is at a {VENUES.get(venue, 'restaurant')}. "
        f"Remaining for today: {remaining.get('kcal')} kcal, {remaining.get('protein_g')} g protein, "
        f"{remaining.get('carbs_g')} g carbs, {remaining.get('fats_g')} g fat. Nutrition strategy: {strategy or 'balanced'}. "
        "Recommend what to order and HOW (portion, swaps, sauces) to stay within the remaining budget and hit protein. "
        "Prefer dishes the user mentioned or that are visible on the menu photo; if none fit, give the closest realistic option. "
        f"Write every text field strictly in {names}. Be concrete and short."
    )
    parts: list = [{"type": "text", "text": (want or "").strip()[:500] or "What should I order here?"}]
    if image is not None:
        b64 = base64.b64encode(image.getvalue()).decode()
        parts.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "low"}})
    resp = await get_openai_client().beta.chat.completions.parse(
        model=settings.AI_VISION_MODEL if image is not None else settings.AI_CHAT_MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": parts}],
        response_format=EatOutAdvice,
        temperature=0.4,
    )
    advice = resp.choices[0].message.parsed
    if advice is None:
        raise ValueError("no advice")
    advice.picks = advice.picks[:3]
    advice.avoid = advice.avoid[:3]
    return advice


# --- 6. TEXNIKA TEKSHIRUVI: 1 set videosidan olingan kadrlar (RAM'da, saqlanmaydi) ---
class FormCheckResult(BaseModel):
    verdict: str = Field(description="good | fix | unsafe | unclear (kadrlarda mashq ko'rinmasa)")
    score: int = Field(description="Texnika bahosi 0-10")
    good_points: List[str] = Field(description="1-3 ta to'g'ri bajarilgan narsa")
    issues: List[str] = Field(description="0-3 ta xato, eng xavflisi birinchi")
    fixes: List[str] = Field(description="Har bir xato uchun aniq tuzatish ko'rsatmasi")
    summary: str = Field(description="1-2 gap umumiy xulosa")


async def form_check_ai(exercise_name: str, cues: List[str], frames: List[BytesIO], lang: str = "uz") -> FormCheckResult:
    names = {"uz": "Uzbek", "ru": "Russian", "en": "English"}.get(lang, "Uzbek")
    system = (
        f"You are an experienced strength coach reviewing exercise technique. Exercise: '{exercise_name}'. "
        f"Key cues: {cues}. The images are frames in time order from one set. "
        "Judge range of motion, joint alignment (knees, lower back, shoulders, wrists), tempo/control and bar or body path. "
        "Flag anything that risks injury first (verdict 'unsafe'). If the frames do not show this exercise or a person, verdict 'unclear'. "
        "Never identify the person. Be specific and encouraging. "
        f"Write every text field strictly in {names}."
    )
    parts: list = [{"type": "text", "text": "Check my technique."}]
    for f in frames:
        b64 = base64.b64encode(f.getvalue()).decode()
        parts.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "low"}})
    resp = await get_openai_client().beta.chat.completions.parse(
        model=settings.AI_VISION_MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": parts}],
        response_format=FormCheckResult,
        temperature=0.3,
    )
    res = resp.choices[0].message.parsed
    if res is None:
        raise ValueError("no result")
    if res.verdict not in ("good", "fix", "unsafe", "unclear"):
        res.verdict = "fix"
    res.score = max(0, min(10, res.score))
    return res


# --- 7. OLDIN / KEYIN: ikki progress rasmini taqqoslash va rejani kuchaytirish ---
class ProgressComparison(BaseModel):
    summary: str = Field(description="2-3 gap: nima o'zgardi, rag'batlantiruvchi va halol")
    improved: List[str] = Field(description="Yaxshilangan joylar (qisqa, foydalanuvchi tilida)")
    still_lagging: List[str] = Field(description="Hali orqada qolgan mushaklar: FAQAT berilgan kalitlar ro'yxatidan")
    plan_advice: str = Field(description="Keyingi bosqich uchun 1-2 gap: nimani kuchaytirish kerak")


async def compare_progress_ai(
    before: BytesIO, after: BytesIO, days: int, weight_before: Optional[float], weight_after: Optional[float], goal_name: str, muscle_keys: List[str], lang: str = "uz"
) -> ProgressComparison:
    """Ikkala rasm ham RAM'dan yuboriladi. Odamni aniqlamaymiz — faqat tana o'zgarishini baholaymiz."""
    names = {"uz": "Uzbek", "ru": "Russian", "en": "English"}.get(lang, "Uzbek")
    system = (
        f"You are an honest physique coach. Image 1 is BEFORE, image 2 is AFTER, {days} days apart. "
        f"Body weight: {weight_before or 'unknown'} kg -> {weight_after or 'unknown'} kg. Target physique: {goal_name}. "
        "Compare visible muscle size, definition and body fat; lighting/pose differences must not be mistaken for progress. "
        f"still_lagging must use ONLY these keys: {muscle_keys}. Never identify the person. "
        f"Write summary, improved and plan_advice strictly in {names}."
    )
    content: list = [{"type": "text", "text": "Compare my before and after."}]
    for img in (before, after):
        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64.b64encode(img.getvalue()).decode()}", "detail": "low"}})
    resp = await get_openai_client().beta.chat.completions.parse(
        model=settings.AI_VISION_MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": content}],
        response_format=ProgressComparison,
        temperature=0.3,
    )
    res = resp.choices[0].message.parsed
    if res is None:
        raise ValueError("no comparison")
    res.still_lagging = [m for m in dict.fromkeys(res.still_lagging) if m in muscle_keys][:4]
    return res
