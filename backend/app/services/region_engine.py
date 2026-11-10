from enum import Enum
from typing import Dict, Any, Optional
from pydantic import BaseModel

class RegionCode(str, Enum):
    UZ = "UZ"           # O'zbekiston (Start nuqtasi)
    CIS = "CIS"         # MDH (Rossiya, Qozog'iston, Belarus va h.k.)
    GLOBAL = "GLOBAL"   # Butun dunyo (AQSh, Yevropa, BAA va h.k.)

class UnitSystem(str, Enum):
    METRIC = "metric"       # kg, cm
    IMPERIAL = "imperial"   # lbs, inches

class RegionPricing(BaseModel):
    currency: str
    amount_str: str
    stars_price: int
    allowed_payment_methods: list[str]

REGION_CONFIGS: Dict[RegionCode, Dict[str, Any]] = {
    RegionCode.UZ: {
        "pricing": RegionPricing(
            currency="UZS",
            amount_str="67 000 so'm",  # haqiqiy qiymat: settings.PRO_PRICE_UZS
            stars_price=250, # Telegram Stars muqobili (~$5)
            allowed_payment_methods=["payme", "click", "telegram_stars"]
        ),
        "default_units": UnitSystem.METRIC,
        "food_priority": ["uzbek_national", "central_asian", "street_fast_food"],
        "default_lang": "uz"
    },
    RegionCode.CIS: {
        "pricing": RegionPricing(
            currency="RUB",
            amount_str="690 ₽",
            stars_price=350,
            allowed_payment_methods=["telegram_stars", "yookassa"]
        ),
        "default_units": UnitSystem.METRIC,
        "food_priority": ["post_soviet", "european", "shawarma_street"],
        "default_lang": "ru"
    },
    RegionCode.GLOBAL: {
        "pricing": RegionPricing(
            currency="USD",
            amount_str="$12.99",
            stars_price=650, # ~ $13
            allowed_payment_methods=["telegram_stars", "stripe", "crypto_ton"]
        ),
        "default_units": UnitSystem.IMPERIAL,
        "food_priority": ["western_fast_food", "mediterranean", "asian_macro", "us_chains"],
        "default_lang": "en"
    }
}

def detect_user_region(lang_code: Optional[str] = None, phone_number: Optional[str] = None) -> RegionCode:
    """
    Foydalanuvchining Telegram tili yoki telefon raqami prefiksiga qarab
    boshlang'ich hududni aniqlaydi.
    """
    if phone_number:
        clean_phone = phone_number.replace("+", "").strip()
        if clean_phone.startswith("998"):
            return RegionCode.UZ
        elif clean_phone.startswith(("7", "375", "996", "992")):
            return RegionCode.CIS
        else:
            return RegionCode.GLOBAL

    if lang_code:
        lang_code = lang_code.lower()
        if lang_code == "uz":
            return RegionCode.UZ
        elif lang_code in ["ru", "be", "kk", "tg"]:
            return RegionCode.CIS
        else:
            return RegionCode.GLOBAL

    return RegionCode.UZ  # Standart bo'yicha O'zbekiston (start bozori)


def convert_weight(weight: float, from_unit: UnitSystem, to_unit: UnitSystem) -> float:
    """Metrik (kg) va Imperial (lbs) o'rtasida konvertatsiya"""
    if from_unit == to_unit:
        return weight
    if from_unit == UnitSystem.METRIC and to_unit == UnitSystem.IMPERIAL:
        return round(weight * 2.20462, 1)  # kg -> lbs
    elif from_unit == UnitSystem.IMPERIAL and to_unit == UnitSystem.METRIC:
        return round(weight / 2.20462, 1)  # lbs -> kg
    return weight
