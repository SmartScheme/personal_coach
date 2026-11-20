"""Ulashiladigan natija kartalari (1080×1350 JPEG, Instagram/Telegram uchun). Rasm faqat xotirada yasaladi, saqlanmaydi.
Shrift: Montserrat Bold (SIL OFL) — lotin va kirill. Emoji shriftda yo'q, shuning uchun rasmda ishlatilmaydi."""
import asyncio
from io import BytesIO
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import Archetype, BodyScan, MealLog, User, WorkoutSession
from app.services import social
from app.services.retention_engine import streak_state

FONT = str(Path(__file__).resolve().parent.parent / "assets" / "fonts" / "Montserrat-Bold.ttf")
W, H = 1080, 1350
LIME, WHITE, GREY, BG = (163, 230, 53), (255, 255, 255), (148, 163, 184), (11, 17, 32)


def _font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT, size)


def _fit(draw: ImageDraw.ImageDraw, text: str, size: int, max_w: int) -> ImageFont.FreeTypeFont:
    """Matn sig'magunicha shriftni kichraytiradi (uzun ismlar kartadan chiqib ketmasin)."""
    while size > 18 and draw.textlength(text, font=_font(size)) > max_w:
        size -= 4
    return _font(size)


def render(title: str, big: str, big_label: str, stats: List[Tuple[str, str]], footer: str, bot_username: str) -> bytes:
    base = Image.new("RGB", (W, H), BG)
    glow = Image.new("RGB", (W, H), BG)
    gd = ImageDraw.Draw(glow)
    gd.ellipse((int(W * 0.15), -250, int(W * 1.25), 700), fill=(48, 78, 20))
    gd.ellipse((-300, H - 500, 500, H + 200), fill=(30, 41, 80))
    img = Image.blend(base, glow.filter(ImageFilter.GaussianBlur(160)), 0.9)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle((70, 70, 330, 128), radius=29, fill=LIME)
    d.text((200, 99), "IRON FORM AI", font=_font(30), fill=BG, anchor="mm")
    d.text((70, 190), title, font=_fit(d, title, 64, W - 140), fill=WHITE)

    d.text((W // 2, 520), big, font=_fit(d, big, 230, W - 140), fill=LIME, anchor="mm")
    d.text((W // 2, 675), big_label, font=_fit(d, big_label, 44, W - 140), fill=GREY, anchor="mm")

    box_w, box_h, gap, top = (W - 140 - 30) // 2, 170, 30, 770
    for i, (value, label) in enumerate(stats[:4]):
        x = 70 + (i % 2) * (box_w + gap)
        y = top + (i // 2) * (box_h + gap)
        d.rounded_rectangle((x, y, x + box_w, y + box_h), radius=36, fill=(22, 30, 48), outline=(51, 65, 85), width=2)
        d.text((x + box_w // 2, y + 68), value, font=_fit(d, value, 64, box_w - 40), fill=WHITE, anchor="mm")
        d.text((x + box_w // 2, y + 128), label, font=_fit(d, label, 30, box_w - 40), fill=GREY, anchor="mm")

    d.text((W // 2, H - 130), footer, font=_fit(d, footer, 40, W - 140), fill=WHITE, anchor="mm")
    d.text((W // 2, H - 75), f"t.me/{bot_username}", font=_font(36), fill=LIME, anchor="mm")

    out = BytesIO()
    img.save(out, "JPEG", quality=88)
    return out.getvalue()


# --- Kartalar mazmuni ---
async def week_card(db: AsyncSession, user: User) -> bytes:
    start = social.week_start()
    lb = await social.leaderboard(db, user)
    meals = (await db.execute(select(func.count()).select_from(MealLog).where(MealLog.user_id == user.id, MealLog.logged_at >= start))).scalar_one()
    workouts = (await db.execute(select(func.count()).select_from(WorkoutSession).where(
        WorkoutSession.user_id == user.id, WorkoutSession.is_completed.is_(True), WorkoutSession.created_at >= start))).scalar_one()
    L = CARD.get(user.lang, CARD["uz"])
    place = lb["me"]["rank"]
    return await asyncio.to_thread(  # Pillow CPU ishi event-loop'ni (bot webhook) to'xtatmasin
        render,
        L["week"], str(lb["me"]["points"]), L["points"] + (L["place"].format(n=place) if place else ""),
        [(L["days"].format(n=streak_state(user)["days"]), L["streak"]), (str(meals), L["meals"]), (str(workouts), L["workouts"]), (f"{lb['total']}", L["people"])],
        L["footer"], settings.BOT_USERNAME,
    )


async def scan_card(db: AsyncSession, user: User) -> bytes:
    scan = (await db.execute(select(BodyScan).where(BodyScan.user_id == user.id).order_by(BodyScan.id.desc()).limit(1))).scalar_one_or_none()
    if not scan:
        raise LookupError("no body scan")
    arch = await db.get(Archetype, user.archetype_id) if user.archetype_id else None
    goal = (getattr(arch, f"name_{user.lang}", None) or getattr(arch, "name_uz", None) or "—") if arch else "—"
    L = CARD.get(user.lang, CARD["uz"])
    bf = f"{round(scan.estimated_bf_min)}–{round(scan.estimated_bf_max)}%"
    return await asyncio.to_thread(  # Pillow CPU ishi event-loop'ni (bot webhook) to'xtatmasin
        render,
        L["scan"], f"{scan.hero_match_pct}%", L["match"].format(goal=goal),
        [(bf, L["bf"]), (L["days"].format(n=streak_state(user)["days"]), L["streak"])], L["footer"], settings.BOT_USERNAME,
    )


CARD = {
    "uz": {"week": "Mening haftam", "points": "ball", "place": "  •  reytingda {n}-o'rin", "days": "{n} kun", "streak": "olov", "meals": "ovqat",
           "workouts": "mashq", "people": "ishtirokchi", "footer": "Sen ham sinab ko'r — bepul", "scan": "AI tanamni skanerladi",
           "match": "maqsadga moslik: {goal}", "bf": "yog' foizi"},
    "ru": {"week": "Моя неделя", "points": "баллов", "place": "  •  {n}-е место", "days": "{n} дн.", "streak": "серия", "meals": "еда",
           "workouts": "тренировки", "people": "участников", "footer": "Попробуй и ты — бесплатно", "scan": "AI просканировал моё тело",
           "match": "совпадение с целью: {goal}", "bf": "процент жира"},
    "en": {"week": "My week", "points": "points", "place": "  •  rank #{n}", "days": "{n} days", "streak": "streak", "meals": "meals",
           "workouts": "workouts", "people": "players", "footer": "Try it yourself — free", "scan": "AI scanned my body",
           "match": "goal match: {goal}", "bf": "body fat"},
}


