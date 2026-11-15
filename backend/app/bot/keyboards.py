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
    """Tana maqsadi tanlash (erkak va ayollar uchun). Rasmli tanlash — Mini App'da."""
    titles = {
        "uz": {"toji_fushiguro": "⚡️ Atletik V-shakl", "guts_berserk": "🏋️ Kuch va massa", "baki_hanma": "🥋 Funksional jangchi",
               "cbum_classic": "🏆 Klassik estetika", "fight_club": "🔥 Quruq relyef", "athletic_hourglass": "⏳ Atletik qum soati", "toned_lean": "🌿 Tonusli va ozg'in"},
        "ru": {"toji_fushiguro": "⚡️ Атлетический V-силуэт", "guts_berserk": "🏋️ Сила и масса", "baki_hanma": "🥋 Функциональный боец",
               "cbum_classic": "🏆 Классическая эстетика", "fight_club": "🔥 Сухой рельеф", "athletic_hourglass": "⏳ Атлетические песочные часы", "toned_lean": "🌿 Подтянутая и стройная"},
        "en": {"toji_fushiguro": "⚡️ Lean Athlete", "guts_berserk": "🏋️ Strength & Mass", "baki_hanma": "🥋 Functional Fighter",
               "cbum_classic": "🏆 Classic Aesthetic", "fight_club": "🔥 Shredded Lean", "athletic_hourglass": "⏳ Athletic Hourglass", "toned_lean": "🌿 Toned & Lean"},
    }
    t = titles.get(lang, titles["uz"])
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=label, callback_data=f"hero_{key}")] for key, label in t.items()])


def get_webapp_keyboard(lang: str = "uz", path: str = "", community: bool = False) -> InlineKeyboardMarkup:
    """Telegram Mini App'ni ochuvchi WebApp tugmasi; community=True — ostida jamoa guruhi tugmasi"""
    url = f"{settings.WEBAPP_URL}{path}"
    labels = {
        "uz": "🚀 Cho'ntakdagi Zalni Ochish (Mini App)",
        "ru": "🚀 Открыть Зал в Кармане (Mini App)",
        "en": "🚀 Open Pocket Gym (Mini App)"
    }
    rows = [[InlineKeyboardButton(text=labels.get(lang, labels["uz"]), web_app=WebAppInfo(url=url))]]
    if community and settings.COMMUNITY_URL:
        rows.append([InlineKeyboardButton(text=COMMUNITY_LABEL.get(lang, COMMUNITY_LABEL["uz"]), url=settings.COMMUNITY_URL)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


COMMUNITY_LABEL = {"uz": "👥 Jamoaga qo'shil (challenge + sovg'alar)", "ru": "👥 Вступить в сообщество (челленджи + призы)", "en": "👥 Join the community (challenges + prizes)"}
