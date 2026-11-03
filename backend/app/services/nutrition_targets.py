from typing import Dict

# Maqsad bo'yicha kaloriya tuzatishi (TDEE ga nisbatan) va oqsil me'yori (g/kg)
GOAL_ADJUST = {"fat_loss": 0.80, "recomp": 0.95, "strength": 1.05, "muscle_gain": 1.10}
PROTEIN_PER_KG = {"fat_loss": 2.2, "recomp": 2.0, "strength": 1.8, "muscle_gain": 1.9}
ACTIVITY = 1.55  # haftada 3-5 mashq


def compute_targets(sex: str, height_cm: float, weight_kg: float, age: int, goal: str) -> Dict[str, int]:
    """Mifflin-St Jeor asosida kunlik KBJU. Yog' = 25% kaloriya, qolgani uglevod."""
    bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + (5 if sex == "male" else -161)
    kcal = round(bmr * ACTIVITY * GOAL_ADJUST[goal] / 10) * 10
    protein = round(weight_kg * PROTEIN_PER_KG[goal])
    fats = round(kcal * 0.25 / 9)
    carbs = max(0, round((kcal - protein * 4 - fats * 9) / 4))
    return {"target_kcal": kcal, "target_protein_g": protein, "target_carbs_g": carbs, "target_fats_g": fats}
