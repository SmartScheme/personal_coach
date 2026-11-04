"""Shtrix-kod -> mahsulot KBJU (OpenFoodFacts, ochiq baza). Natija Redis'da 7 kun keshlanadi."""
import json
from typing import Optional

import httpx

from app.core.redis import get_redis

OFF_URL = "https://world.openfoodfacts.org/api/v2/product/{code}.json?fields=product_name,brands,nutriments"


async def lookup(code: str) -> Optional[dict]:
    key = f"barcode:{code}"
    try:
        cached = await get_redis().get(key)
        if cached:
            data = json.loads(cached)
            return data or None
    except Exception:
        pass
    async with httpx.AsyncClient(timeout=8, headers={"User-Agent": "PeakCoach/1.0"}) as client:
        r = await client.get(OFF_URL.format(code=code))
    product = None
    if r.status_code == 200 and r.json().get("status") == 1:
        p = r.json()["product"]
        n = p.get("nutriments", {})
        kcal = n.get("energy-kcal_100g") or (n.get("energy_100g", 0) / 4.184 if n.get("energy_100g") else None)
        if kcal is not None:
            product = {
                "code": code,
                "name": (p.get("product_name") or "").strip()[:120] or code,
                "brand": (p.get("brands") or "").split(",")[0].strip()[:60],
                "per100": {
                    "kcal": round(float(kcal)),
                    "protein_g": round(float(n.get("proteins_100g") or 0), 1),
                    "carbs_g": round(float(n.get("carbohydrates_100g") or 0), 1),
                    "fats_g": round(float(n.get("fat_100g") or 0), 1),
                },
            }
    try:  # topilmaganini ham qisqa keshlaymiz — bir xil kodni qayta-qayta so'ramaslik uchun
        await get_redis().set(key, json.dumps(product or {}), ex=7 * 86400 if product else 3600)
    except Exception:
        pass
    return product
