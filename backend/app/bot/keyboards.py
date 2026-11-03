from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from app.core.config import settings

def get_language_keyboard() -> InlineKeyboardMarkup:
    """Til tanlash tugmalari"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang_uz"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"),
                InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en")
            ]
        ]
    )

def get_archetype_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    """Anime va kino qahramonlarini tanlash klaviaturasi"""
    titles = {
        "uz": {
            "toji": "⚡️ Toji Fushiguro (V-Taper)",
            "baki": "🥋 Baki Hanma (Jangovar Relyef)",
            "guts": "🗡 Guts — Berserk (Massiv Kuch)",
            "cbum": "🏆 CBum (Oltin Proporsiya)",
            "fight": "🥊 Fight Club (Quruq Relyef)"
        },
        "ru": {
            "toji": "⚡️ Тоджи Фушигуро (V-Taper)",
            "baki": "🥋 Баки Ханма (Боевой Рельеф)",
            "guts": "🗡 Гатс — Берсерк (Массивная Сила)",
            "cbum": "🏆 Крис Бамстед (Золотая Эра)",
            "fight": "🥊 Бойцовский клуб (Сушка)"
        },
        "en": {
            "toji": "⚡️ Toji Fushiguro (V-Taper)",
            "baki": "🥋 Baki Hanma (Fighter Shred)",
            "guts": "🗡 Guts — Berserk (Raw Mass)",
            "cbum": "🏆 CBum (Classic Physique)",
            "fight": "🥊 Fight Club (Shredded)"
        }
    }
    t = titles.get(lang, titles["uz"])

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t["toji"], callback_data="hero_toji_fushiguro")],
            [InlineKeyboardButton(text=t["baki"], callback_data="hero_baki_hanma")],
            [InlineKeyboardButton(text=t["guts"], callback_data="hero_guts_berserk")],
            [InlineKeyboardButton(text=t["cbum"], callback_data="hero_cbum_classic")],
            [InlineKeyboardButton(text=t["fight"], callback_data="hero_fight_club")]
        ]
    )

def get_webapp_keyboard(lang: str = "uz", path: str = "") -> InlineKeyboardMarkup:
    """Telegram Mini App'ni ochuvchi WebApp tugmasi"""
    url = f"{settings.WEBAPP_URL}{path}"
    labels = {
        "uz": "🚀 Cho'ntakdagi Zalni Ochish (Mini App)",
        "ru": "🚀 Открыть Зал в Кармане (Mini App)",
        "en": "🚀 Open Pocket Gym (Mini App)"
    }
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=labels.get(lang, labels["uz"]),
                    web_app=WebAppInfo(url=url)
                )
            ]
        ]
    )
