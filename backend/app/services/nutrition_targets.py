from typing import Dict, Optional

# Maqsad bo'yicha kaloriya tuzatishi (TDEE ga nisbatan) va oqsil me'yori (g/kg)
GOAL_ADJUST = {"fat_loss": 0.80, "recomp": 0.95, "strength": 1.05, "muscle_gain": 1.10}
PROTEIN_PER_KG = {"fat_loss": 2.2, "recomp": 2.0, "strength": 1.8, "muscle_gain": 1.9}
ACTIVITY = 1.55  # haftada 3-5 mashq
TEEN_MIN_MULT = 0.95


# Spek 4-bo'lim: qahramonning ratsion strategiyasi (tip — o'zbekcha kalit, frontend tarjima qiladi)
ARCHETYPE_DIET = {
    "toji_fushiguro": {"protein_per_kg": 2.4, "tip": "Yuqori oqsil, 0 shakar (engil defitsit — lean recomp)"},
    "guts_berserk": {"kcal_mult": 1.08, "carb_share": 0.50, "tip": "Yuqori uglevod va oqsil (profitsit) + kreatin 5 g/kun"},
    "baki_hanma": {"protein_per_kg": 2.2, "tip": "Qat'iy oqsil normasi, suv-tuz va elektrolitlar"},
    "cbum_classic": {"carb_cycling": True, "tip": "Mashq kuni uglevod ko'p, dam kuni kam (carb cycling)"},
    "athletic_hourglass": {"protein_per_kg": 1.9, "tip": "Muvozanatli oqsil, sifatli uglevod, kaloriya biroz defitsitda"},
    "toned_lean": {"protein_per_kg": 1.8, "kcal_mult": 0.96, "tip": "Yengil defitsit, ko'p sabzavot va oqsil, barqaror energiya"},
    "fight_club": {"kcal_mult": 0.92, "tip": "Kuchli kaloriya defitsiti (aggressive cut) + 12 000 qadam"},
}


def compute_targets(sex: str, height_cm: float, weight_kg: float, age: int, goal: str, archetype_id: Optional[str] = None) -> Dict[str, int]:
    """Mifflin-St Jeor asosida kunlik KBJU; qahramon strategiyasi (oqsil, uglevod ulushi, kaloriya) ustiga qo'llanadi."""
    diet = ARCHETYPE_DIET.get(archetype_id or "", {})
    bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + (5 if sex == "male" else -161)
    mult = GOAL_ADJUST[goal] * diet.get("kcal_mult", 1.0)
    if age < 18:  # o'sayotgan organizm: keskin defitsit yo'q (saqlash darajasidan ko'pi bilan 5% kam)
        mult = max(mult, TEEN_MIN_MULT)
    kcal = round(bmr * ACTIVITY * mult / 10) * 10
    protein = round(weight_kg * max(PROTEIN_PER_KG[goal], diet.get("protein_per_kg", 0)))
    if "carb_share" in diet:
        carbs = round(kcal * diet["carb_share"] / 4)
        fats = max(0, round((kcal - protein * 4 - carbs * 4) / 9))
        return {"target_kcal": kcal, "target_protein_g": protein, "target_carbs_g": carbs, "target_fats_g": fats}
    fats = round(kcal * 0.25 / 9)
    carbs = max(0, round((kcal - protein * 4 - fats * 9) / 4))
    return {"target_kcal": kcal, "target_protein_g": protein, "target_carbs_g": carbs, "target_fats_g": fats}


def daily_targets(base: Dict[str, int], archetype_id: Optional[str], trained_today: bool) -> Dict[str, object]:
    """Bugungi maqsad: Klassik estetika uchun carb cycling (mashq kuni +25% uglevod, dam kuni -25%), boshqalarda o'zgarishsiz."""
    diet = ARCHETYPE_DIET.get(archetype_id or "", {})
    out = dict(base)
    cycle = None
    if diet.get("carb_cycling"):
        cycle = "high" if trained_today else "low"
        carbs = round(base["carbs_g"] * (1.25 if trained_today else 0.75))
        out["kcal"] = base["kcal"] + (carbs - base["carbs_g"]) * 4
        out["carbs_g"] = carbs
    return {"targets": out, "strategy": {"archetype": archetype_id, "tip": diet.get("tip"), "carb_cycle": cycle}}


def apply_targets(user) -> bool:
    """Bo'y/vazn/yosh/maqsad o'zgarganda kunlik KBJU ni qayta hisoblaydi. Ma'lumot yetarli bo'lmasa — False."""
    if not (user.height_cm and user.weight_kg and user.age):
        return False
    profile = user.ai_profile or {}
    goal = profile.get("goal") if profile.get("goal") in GOAL_ADJUST else "recomp"
    for field, val in compute_targets(profile.get("sex", "male"), user.height_cm, user.weight_kg, user.age, goal, user.archetype_id).items():
        setattr(user, field, val)
    return True
