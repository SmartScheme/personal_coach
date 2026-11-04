"""Shaxsiy haftalik xarid ro'yxati: kunlik KBJU me'yori x 7 kun -> aniq mahsulot miqdorlari.

Nomlar o'zbekcha kalit (frontend t() bilan tarjima qiladi). Qiymatlar xom mahsulotning taxminiy o'rtachasi.
"""
import math
from dataclasses import dataclass
from datetime import date
from typing import Dict, List


@dataclass(frozen=True)
class Food:
    id: str
    name: str
    unit: str  # "kg" yoki "dona"
    step: float  # do'kondan olinadigan eng kichik qadam (yuqoriga yaxlitlanadi)
    protein: float  # 1 birlikda (1 kg yoki 1 dona), gramm
    carbs: float
    fats: float
    kcal: float


FOODS: Dict[str, Food] = {f.id: f for f in [
    Food("chicken", "Tovuq ko'kragi (filesi)", "kg", 0.5, 230, 0, 15, 1200),
    Food("eggs", "Tuxum", "dona", 10, 6.3, 0.4, 5, 75),
    Food("tvorog", "Tvorog (5%)", "kg", 0.5, 170, 30, 50, 1210),
    Food("yogurt", "Yunon yogurti", "kg", 0.5, 100, 40, 20, 730),
    Food("beef", "Mol go'shti (yog'siz)", "kg", 0.5, 200, 0, 100, 1700),
    Food("fish", "Baliq (losos yoki tuna)", "kg", 0.5, 220, 0, 60, 1400),
    Food("lentils", "Yasmiq yoki no'xat (quruq)", "kg", 0.5, 230, 600, 15, 3400),
    Food("beans", "Loviya (quruq yoki konserva)", "kg", 0.5, 210, 600, 15, 3300),
    Food("rice", "Guruch", "kg", 0.5, 70, 780, 6, 3600),
    Food("oats", "Suli yormasi", "kg", 0.5, 130, 600, 65, 3700),
    Food("potato", "Kartoshka", "kg", 1, 20, 170, 1, 770),
    Food("veg", "Sabzavotlar (pomidor, bodring, karam, sabzi)", "kg", 1, 12, 50, 2, 250),
    Food("fruit", "Mevalar (olma, banan)", "kg", 1, 5, 140, 2, 600),
    Food("nuts", "Yong'oq yoki bodom", "kg", 0.25, 200, 150, 500, 6000),
]}

# Oqsil manbalari ulushi va mintaqaga mos tanlov (UZ/MDH bozorida tvorog va mol go'shti, boshqa joyda yogurt va baliq)
PROTEIN_SPLIT_LOCAL = [("chicken", 0.35), ("eggs", 0.20), ("tvorog", 0.20), ("beef", 0.15), ("lentils", 0.10)]
PROTEIN_SPLIT_GLOBAL = [("chicken", 0.35), ("eggs", 0.20), ("yogurt", 0.20), ("fish", 0.15), ("beans", 0.10)]
CARB_SPLIT = [("rice", 0.45), ("oats", 0.30), ("potato", 0.25)]
# Oqsilning ~15% i yorma, sabzavot va mevadan keladi — asosiy manbalar qolgan 85% ni yopadi
PROTEIN_FROM_SOURCES = 0.85


def _round_to(x: float, step: float) -> float:
    """Eng yaqin do'kon qadamiga (kamida bitta qadam): ortiqcha xarid qilinmasin."""
    return max(step, math.floor(x / step + 0.5) * step) if x > 0 else 0


def current_week(today: date | None = None) -> str:
    y, w, _ = (today or date.today()).isocalendar()
    return f"{y}-W{w:02d}"


def weekly_plan(targets: Dict[str, float], region: str) -> Dict:
    """Bir haftalik ro'yxat: oqsil to'liq yopiladi, uglevod va yog' qolgan qismi bilan to'ldiriladi."""
    week = {k: (targets.get(k) or 0) * 7 for k in ("kcal", "protein_g", "carbs_g", "fats_g")}
    qty: Dict[str, float] = {}

    for fid, share in PROTEIN_SPLIT_LOCAL if region in ("UZ", "CIS") else PROTEIN_SPLIT_GLOBAL:
        qty[fid] = _round_to(week["protein_g"] * PROTEIN_FROM_SOURCES * share / FOODS[fid].protein, FOODS[fid].step)

    # Sabzavot har kuni ~400 g, meva kaloriyaga qarab
    qty["veg"] = 3.0
    qty["fruit"] = 2.0 if week["kcal"] < 7 * 2200 else 3.0

    carbs_so_far = sum(FOODS[f].carbs * q for f, q in qty.items())
    carbs_left = max(0.0, week["carbs_g"] - carbs_so_far)
    for fid, share in CARB_SPLIT:
        qty[fid] = _round_to(carbs_left * share / FOODS[fid].carbs, FOODS[fid].step)

    fats_left = week["fats_g"] - sum(FOODS[f].fats * q for f, q in qty.items())
    if fats_left > 0:
        qty["nuts"] = _round_to(fats_left * 0.6 / FOODS["nuts"].fats, FOODS["nuts"].step)

    items: List[Dict] = []
    for fid, q in qty.items():
        if q <= 0:
            continue
        f = FOODS[fid]
        items.append({
            "id": fid,
            "name": f.name,
            "qty": round(q, 2),
            "unit": f.unit,
            "per_day": round(q / 7, 1) if f.unit == "dona" else round(q * 1000 / 7),  # dona yoki gramm
            "protein_g": round(f.protein * q),
        })
    covered = {
        "protein_g": round(sum(FOODS[i["id"]].protein * i["qty"] for i in items)),
        "kcal": round(sum(FOODS[i["id"]].kcal * i["qty"] for i in items)),
    }
    return {"week_targets": {k: round(v) for k, v in week.items()}, "covered": covered, "items": items}
