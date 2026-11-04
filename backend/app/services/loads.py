"""Ishchi vazn: kuch profili (tajriba + rekordlar) va oldingi mashg'ulotlar asosida progressiv yuklama."""
from typing import Dict, Optional, Tuple

# Rekord so'raladigan asosiy mashqlar: foydalanuvchi "8 marta ko'tara oladigan vazni"ni kiritadi
RECORD_LIFTS = ("flat_barbell_bench", "barbell_squat", "barbell_deadlift", "overhead_press_barbell", "barbell_row")

# Yangi boshlovchi uchun 8-10 takrorlik ishchi vazn / tana vazni (baza, izolyatsiya). Gantelda — bitta gantel.
BASE_RATIO = {
    "barbell": (0.45, 0.20),
    "dumbbell": (0.12, 0.06),
    "cable": (0.30, 0.15),
    "machine": (0.50, 0.20),
    "bodyweight": (0.0, 0.0),
}
# Har bir rekord mashqi uchun yangi boshlovchida kutiladigan nisbat (shaxsiy kuch koeffitsientini topish uchun)
RECORD_EXPECTED = {"flat_barbell_bench": 0.5, "barbell_squat": 0.6, "barbell_deadlift": 0.75, "overhead_press_barbell": 0.3, "barbell_row": 0.45}
EXPERIENCE = {"new": 1.0, "some": 1.5, "experienced": 2.1}


def _step(equipment: str, is_compound: bool) -> float:
    if equipment == "dumbbell":
        return 2.0
    return 2.5 if is_compound else 1.0


def _round(x: float, step: float) -> float:
    return round(round(x / step) * step, 2)


def reps_factor(reps_range: str) -> float:
    """Rekordlar 8 takror uchun: kam takror -> og'irroq, ko'p takror -> yengilroq."""
    try:
        top = int(str(reps_range).replace("–", "-").split("-")[-1])
    except ValueError:
        return 1.0
    return 1.1 if top <= 6 else 1.0 if top <= 10 else 0.88 if top <= 12 else 0.8


def strength_factor(strength: Optional[dict], bodyweight: float) -> float:
    """Tajriba yoki (aniqrog'i) kiritilgan rekordlardan shaxsiy kuch koeffitsienti."""
    strength = strength or {}
    records = {k: v for k, v in (strength.get("records") or {}).items() if k in RECORD_EXPECTED and v}
    if records and bodyweight:
        ratios = [v / (RECORD_EXPECTED[k] * bodyweight) for k, v in records.items()]
        return max(0.5, min(3.5, sum(ratios) / len(ratios)))
    return EXPERIENCE.get(strength.get("experience", "new"), 1.0)


def working_weight(
    ex_id: str,
    equipment: str,
    is_compound: bool,
    reps_range: str,
    bodyweight: Optional[float],
    strength: Optional[dict],
    last: Optional[dict],
) -> Tuple[float, str, Optional[str]]:
    """(vazn, izoh kaliti, izoh qiymati). Izohlar o'zbekcha kalit — frontend t() bilan tarjima qiladi."""
    step = _step(equipment, is_compound)
    if equipment == "bodyweight" and not (last or {}).get("weight") and not ((strength or {}).get("records") or {}).get(ex_id):
        return 0.0, "bodyweight", None
    if last:  # progressiv yuklama: hamma setlar bajarilgan bo'lsa qo'shamiz, aks holda shu vaznda qolamiz
        w = last["weight"]
        if last.get("all_done"):
            return _round(w + step, step), "overload_up", f"{w:g} → {w + step:g}"
        return w, "overload_keep", f"{w:g}"
    records = (strength or {}).get("records") or {}
    if records.get(ex_id):
        return _round(records[ex_id] * reps_factor(reps_range), step), "from_record", f"{records[ex_id]:g}"
    if equipment == "bodyweight":
        return 0.0, "bodyweight", None
    bw = bodyweight or 70.0
    ratio = BASE_RATIO.get(equipment, (0.3, 0.12))[0 if is_compound else 1]
    w = bw * ratio * strength_factor(strength, bw) * reps_factor(reps_range)
    if equipment == "barbell":
        w = max(20.0, w)  # bo'sh shtanga 20 kg
    return max(step, _round(w, step)), "estimated", None
