"""AI kerak bo'lmagan mahalliy KBJU bazasi (spekdagi me'yorlar). Matnli kiritish uchun zaxira yo'l."""
import re
from typing import List, Optional, Tuple

from app.services.ai_vision import FoodNutritionResult

# (kalit so'zlar, nom, porsiya grammi, kkal, oqsil, uglevod, yog') — barchasi 1 porsiyaga
DISHES: List[Tuple[Tuple[str, ...], str, int, int, float, float, float]] = [
    (("osh", "plov", "palov", "плов"), "Osh (to'y oshi)", 380, 820, 24, 92, 38),
    (("somsa", "samsa", "самса"), "Tandir somsa", 150, 420, 14, 32, 26),
    (("lavash", "shawarma", "shaurma", "shavarma", "лаваш", "шаурма"), "Lavash / Shawarma", 300, 720, 30, 68, 28),
    (("yasmiq", "lentil", "чечевиц"), "Yasmiq sho'rva", 300, 220, 14, 32, 3),
    (("mastava", "lagman", "лагман", "мастава"), "Mastava / Lag'mon", 400, 550, 20, 60, 22),
    (("manti", "манты"), "Manti (5 dona)", 250, 420, 20, 44, 18),
    (("shashlik", "kabob", "kebab", "qozonkabob", "шашлык", "кебаб"), "Kabob / Shashlik", 150, 375, 33, 0, 27),
    (("non", "bread", "хлеб", "лепешка", "lepyoshka"), "Non", 60, 160, 5, 32, 1),
    (("tuxum", "egg", "яйц", "яйцо"), "Tuxum", 55, 75, 6.3, 0.4, 5),
    (("tovuq", "chicken", "курин", "курица", "филе"), "Tovuq ko'kragi", 150, 248, 46, 0, 5),
    (("guruch", "rice", "рис"), "Guruch (pishgan)", 150, 195, 4, 42, 0.5),
    (("tvorog", "cottage", "творог"), "Tvorog", 150, 180, 24, 5, 7),
    (("qatiq", "yogurt", "йогурт", "кефир", "kefir"), "Qatiq / yogurt", 200, 120, 8, 10, 5),
    (("sut", "milk", "молок"), "Sut", 200, 100, 6.6, 9.6, 5.4),
    (("banan", "banana", "банан"), "Banan", 120, 105, 1.3, 27, 0.4),
    (("olma", "apple", "яблок"), "Olma", 180, 80, 0.4, 21, 0.3),
    (("kartoshka", "potato", "картоф"), "Kartoshka", 150, 115, 3, 26, 0.2),
    (("makaron", "pasta", "макарон", "паста"), "Makaron (pishgan)", 200, 320, 11, 62, 2),
    (("suli", "oat", "овсян"), "Suli bo'tqasi", 200, 140, 5, 24, 3),
    (("baliq", "fish", "salmon", "рыб", "лосос"), "Baliq", 150, 300, 33, 0, 18),
    (("mol go'shti", "beef", "steak", "steyk", "говядин", "стейк", "go'sht", "гост"), "Mol go'shti", 150, 375, 39, 0, 23),
    (("burger", "бургер"), "Burger", 250, 540, 25, 45, 28),
    (("pizza", "пицц"), "Pitsa (1 bo'lak)", 110, 285, 12, 36, 10),
    (("protein", "whey", "протеин"), "Protein kokteyl", 30, 120, 24, 3, 1.5),
    (("yong'oq", "yongoq", "peanut", "арахис", "орех"), "Yong'oq", 30, 170, 7, 5, 14),
]

_GRAMS = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:g|gr|gram|gramm|г|гр|грамм|ml|мл)\b", re.I)
_COUNT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:ta|dona|шт|x|х|порци\w*|porsiya|piece|pcs)?\b", re.I)
_SPLIT = re.compile(r"(?<!\d),|,(?!\d)|;|\+|&|\bva\b|\bи\b|\band\b|\bbilan\b|\bhamda\b|\n", re.I)


NAME_I18N = {
    "Osh (to'y oshi)": ("Плов (свадебный)", "Plov (wedding)"), "Tandir somsa": ("Самса из тандыра", "Tandoor samsa"),
    "Lavash / Shawarma": ("Лаваш / шаурма", "Lavash / shawarma"), "Yasmiq sho'rva": ("Чечевичный суп", "Lentil soup"),
    "Mastava / Lag'mon": ("Мастава / лагман", "Mastava / lagman"), "Manti (5 dona)": ("Манты (5 шт)", "Manti (5 pcs)"),
    "Kabob / Shashlik": ("Кебаб / шашлык", "Kebab / shashlik"), "Non": ("Лепёшка", "Bread"), "Tuxum": ("Яйцо", "Egg"),
    "Tovuq ko'kragi": ("Куриная грудка", "Chicken breast"), "Guruch (pishgan)": ("Рис (варёный)", "Rice (cooked)"),
    "Tvorog": ("Творог", "Cottage cheese"), "Qatiq / yogurt": ("Катык / йогурт", "Yogurt"), "Sut": ("Молоко", "Milk"),
    "Banan": ("Банан", "Banana"), "Olma": ("Яблоко", "Apple"), "Kartoshka": ("Картофель", "Potato"),
    "Makaron (pishgan)": ("Макароны (варёные)", "Pasta (cooked)"), "Suli bo'tqasi": ("Овсянка", "Oatmeal"), "Baliq": ("Рыба", "Fish"),
    "Mol go'shti": ("Говядина", "Beef"), "Burger": ("Бургер", "Burger"), "Pitsa (1 bo'lak)": ("Пицца (кусок)", "Pizza (slice)"),
    "Protein kokteyl": ("Протеиновый коктейль", "Protein shake"), "Yong'oq": ("Орехи", "Nuts"),
}


def _dish_name(name: str, lang: str) -> str:
    ru_en = NAME_I18N.get(name)
    return name if not ru_en or lang == "uz" else ru_en[0 if lang == "ru" else 1]


def _norm(text: str) -> str:
    return text.lower().replace("‘", "'").replace("’", "'").replace("`", "'").replace("ʻ", "'")


def parse_meal(text: str, lang: str = "uz") -> Optional[dict]:
    """'2 ta somsa, 200g tovuq va yasmiq sho'rva' => jami KBJU. Hech narsa tanilmasa None."""
    total = {"kcal": 0.0, "p": 0.0, "c": 0.0, "f": 0.0, "g": 0.0}
    names: List[str] = []
    unmatched: List[str] = []
    all_grams = True
    for seg in _SPLIT.split(_norm(text)):
        matched = False
        for keys, name, portion_g, kcal, p, c, f in DISHES:
            if not any(re.search(rf"(?<!\w){re.escape(k)}\w{{0,4}}(?!\w)", seg) for k in keys):
                continue
            grams = _GRAMS.search(seg)
            if grams:
                factor = float(grams.group(1).replace(",", ".")) / portion_g
            else:
                all_grams = False
                count = _COUNT.search(seg)
                factor = float(count.group(1).replace(",", ".")) if count else 1.0
            factor = max(0.05, min(factor, 20))  # ortiqcha katta qiymatlardan himoya
            total["kcal"] += kcal * factor
            total["p"] += p * factor
            total["c"] += c * factor
            total["f"] += f * factor
            total["g"] += portion_g * factor
            shown = _dish_name(name, lang)
            if grams:  # user yozgan gramm ko'rinsin ("×1.33" emas)
                names.append(f"{shown} {round(portion_g * factor):g} g")
            else:
                names.append(shown if factor == 1 else f"{shown} ×{round(factor, 2):g}")
            matched = True
            break
        if not matched and re.search(r"[^\W\d_]{3,}", seg):
            unmatched.append(seg.strip())
    if not names:
        return None
    return {**total, "names": names, "unmatched": unmatched, "all_grams": all_grams}


GRAMS_TIPS = {
    "uz": "Siz yozgan grammlar bo'yicha hisoblandi.",
    "ru": "Рассчитано по указанным вами граммам.",
    "en": "Calculated from the grams you entered.",
}

TIPS = {
    "uz": "Mahalliy baza bo'yicha taxminiy hisob. Aniqroq natija uchun gramm yozing (masalan: 200g tovuq).",
    "ru": "Приблизительный расчёт по локальной базе. Для точности укажи граммы (например: 200г курицы).",
    "en": "Approximate estimate from the local database. For accuracy include grams (e.g. 200g chicken).",
}


def local_food_result(text: str, lang: str = "uz", strict: bool = False) -> Optional[FoodNutritionResult]:
    """strict=True: biror bo'lak tanilmasa None (AI ga o'tish uchun) — jim tashlab ketib kaloriyani kam hisoblamaslik."""
    m = parse_meal(text or "", lang)
    if not m or (strict and m["unmatched"]):
        return None
    return FoodNutritionResult(
        dish_name=", ".join(m["names"]),
        estimated_weight_g=round(m["g"]),
        calories=round(m["kcal"]),
        protein_g=round(m["p"], 1),
        carbs_g=round(m["c"], 1),
        fats_g=round(m["f"], 1),
        coach_nutrition_tip=(GRAMS_TIPS if m["all_grams"] else TIPS).get(lang, TIPS["uz"]) + (f" ⚠️ {', '.join(m['unmatched'])}" if m["unmatched"] else ""),
    )
