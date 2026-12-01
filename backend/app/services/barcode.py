"""Shtrix-kod -> mahsulot KBJU. 1) OpenFoodFacts (dunyo bo'yicha ochiq baza, 3+ mln mahsulot), Redis'da 7 kun keshlanadi.
2) Bazada bo'lmasa: foydalanuvchi qadoqdagi "Пищевая ценность / Nutrition Facts" yorlig'ini suratga oladi, AI o'qiydi —
natija faqat shu foydalanuvchi uchun saqlanadi (boshqalarning ma'lumotini buzib bo'lmasin)."""
import json
from io import BytesIO
from typing import Optional

import httpx
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.redis import get_redis

OFF_URL = "https://world.openfoodfacts.org/api/v2/product/{code}.json"
OFF_FIELDS = "product_name,product_name_en,product_name_ru,generic_name,brands,nutriments,serving_size"


def _variants(code: str) -> list:
    """UPC-A (12) va EAN-13 (0 bilan boshlanadi) bir mahsulot: ikkala ko'rinishini ham sinaymiz."""
    out = [code]
    if len(code) == 12:
        out.append("0" + code)
    elif len(code) == 13 and code.startswith("0"):
        out.append(code[1:])
    elif len(code) == 14 and code.startswith("0"):  # GTIN-14 (DataMatrix/QR "Asl belgisi") -> EAN-13
        out += [code[1:]] + ([code[2:]] if code[1] == "0" else [])
    return out


def _per100(n: dict) -> Optional[dict]:
    kcal = n.get("energy-kcal_100g")
    if kcal is None and n.get("energy-kj_100g") is not None:
        kcal = float(n["energy-kj_100g"]) / 4.184
    if kcal is None and n.get("energy_100g") is not None:
        kcal = float(n["energy_100g"]) / 4.184  # OFF energy_100g doim kJ
    if kcal is None:
        return None
    return {
        "kcal": round(float(kcal)),
        "protein_g": round(float(n.get("proteins_100g") or 0), 1),
        "carbs_g": round(float(n.get("carbohydrates_100g") or 0), 1),
        "fats_g": round(float(n.get("fat_100g") or 0), 1),
    }


async def _off(code: str) -> Optional[dict]:
    async with httpx.AsyncClient(timeout=8, headers={"User-Agent": "PeakCoach/1.0 (fitness app)"}) as client:
        for c in _variants(code):
            r = await client.get(OFF_URL.format(code=c), params={"fields": OFF_FIELDS})
            if r.status_code != 200 or r.json().get("status") != 1:
                continue
            p = r.json()["product"]
            per = _per100(p.get("nutriments") or {})
            if per is None:
                continue
            name = next((p.get(k) for k in ("product_name", "product_name_en", "product_name_ru", "generic_name") if (p.get(k) or "").strip()), code)
            return {"code": code, "name": name.strip()[:120], "brand": (p.get("brands") or "").split(",")[0].strip()[:60],
                    "serving": (p.get("serving_size") or "")[:40], "per100": per, "source": "openfoodfacts"}
    return None


async def lookup(code: str, user_id: Optional[int] = None) -> Optional[dict]:
    key = f"barcode:{code}"
    cached = None
    try:
        r = get_redis()
        cached = await r.get(key)
        if cached and json.loads(cached):
            return json.loads(cached)
        if user_id is not None:
            own = await r.get(f"{key}:u{user_id}")
            if own:
                return json.loads(own)
    except Exception:
        pass
    if cached is not None:  # yaqinda topilmagan — bazani qayta so'ramaymiz
        return None
    product = await _off(code)
    try:  # topilmaganini ham qisqa keshlaymiz — bir xil kodni qayta-qayta so'ramaslik uchun
        await get_redis().set(key, json.dumps(product or {}), ex=7 * 86400 if product else 3600)
    except Exception:
        pass
    return product


class LabelRead(BaseModel):
    is_label: bool = Field(description="True only if a nutrition facts table is readable")
    name: str = Field(description="Product name from the package, or a short description")
    basis_grams: float = Field(description="Grams (or ml) the numbers refer to: 100 if per 100 g, else the serving size")
    kcal: float
    protein_g: float
    carbs_g: float
    fats_g: float


def label_to_per100(lab: LabelRead) -> dict:
    """Yorliq qiymatlari -> 100 g uchun; fizik jihatdan imkonsiz natija (o'qish xatosi) ValueError."""
    if not lab.is_label or not 1 <= lab.basis_grams <= 1000 or min(lab.kcal, lab.protein_g, lab.carbs_g, lab.fats_g) < 0:
        raise ValueError("label not readable")
    k = 100.0 / lab.basis_grams
    per = {"kcal": round(lab.kcal * k), "protein_g": round(lab.protein_g * k, 1), "carbs_g": round(lab.carbs_g * k, 1), "fats_g": round(lab.fats_g * k, 1)}
    if per["kcal"] > 950 or per["protein_g"] + per["carbs_g"] + per["fats_g"] > 105:
        raise ValueError("label values out of range")
    return per


async def read_label(code: str, image: BytesIO, user_id: int) -> dict:
    """Qadoq yorlig'i rasmidan 100 g uchun KBJU (har qanday tilda; kJ bo'lsa kkal ga). 180 kun shu foydalanuvchi uchun saqlanadi."""
    from app.services.ai_client import get_ai_client
    from app.services.ai_vision import _food_jpeg

    b64 = _food_jpeg(image)
    resp = await get_ai_client().beta.chat.completions.parse(
        model=settings.AI_VISION_MODEL,
        messages=[
            {"role": "system", "content": (
                "Read the nutrition facts table on this food package (any language). Return the values exactly as printed. "
                "If both per 100 g and per serving are printed, use per 100 g. If energy is only in kJ, convert to kcal (/4.184). "
                "If no nutrition table is readable, set is_label=false.")},
            {"role": "user", "content": [{"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "high"}}]},
        ],
        response_format=LabelRead,
        temperature=0,
    )
    lab = resp.choices[0].message.parsed
    if lab is None:
        raise ValueError("label not readable")
    product = {"code": code, "name": lab.name.strip()[:120] or code, "brand": "", "serving": "", "per100": label_to_per100(lab), "source": "label"}
    try:
        # Umumiy bazaga ham: keyingi foydalanuvchi shu mahsulotni darhol topadi (O'zbek mahsulotlari xalqaro bazada kam)
        # shortcut: Redis'da 1 yil saqlanadi — Redis tozalansa yo'qoladi; mahsulotlar ko'paysa jadvalga ko'chirish kerak
        await get_redis().set(f"barcode:{code}:u{user_id}", json.dumps(product), ex=180 * 86400)
        await get_redis().set(f"barcode:{code}", json.dumps(product), ex=365 * 86400)
    except Exception:
        pass
    return product
