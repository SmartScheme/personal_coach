"""Asoschidan xabar (fikr so'rovi): foydalanuvchi shu xabarga javob yozsa — matn adminlarga yetkaziladi, AI murabbiyga emas."""
import html
import logging

from aiogram import F, Router
from aiogram.types import ForceReply, Message

from app.services.card_pay import admin_ids

log = logging.getLogger(__name__)
router = Router()

MARK = "💬"  # xabar boshidagi belgi: javob aynan shu so'rovga ekanini aniqlaymiz
TEXT = {
    "uz": "💬 <b>Salom! Men Miraziz — Iron Form AI asoschisiman.</b>\n\n"
          "Ilovadan foydalanayotganingiz uchun rahmat 🙏 Sizga qulaymi? Nima yetishmayapti yoki nima noqulay?\n\n"
          "Har bir taklif va muammoni o'zim o'qiyman va inobatga olaman — ilovani aynan siz uchun yaxshilaymiz 💪\n\n"
          "✍️ Javobingizni pastdagi maydonga yozing.",
    "ru": "💬 <b>Привет! Я Миразиз — основатель Iron Form AI.</b>\n\n"
          "Спасибо, что пользуетесь приложением 🙏 Вам удобно? Чего не хватает или что неудобно?\n\n"
          "Каждое предложение и проблему читаю сам и учитываю — улучшаем приложение именно для вас 💪\n\n"
          "✍️ Напишите ответ в поле ниже.",
    "en": "💬 <b>Hi! I'm Miraziz — the founder of Iron Form AI.</b>\n\n"
          "Thanks for using the app 🙏 Is it convenient? What's missing or annoying?\n\n"
          "I read every suggestion and problem myself and take it into account — we improve the app for you 💪\n\n"
          "✍️ Type your reply in the field below.",
}
THANKS = {
    "uz": "🙏 Rahmat! Fikringiz asoschiga yetkazildi. Yana nimadir bo'lsa — bemalol yozing.",
    "ru": "🙏 Спасибо! Ваш отзыв передан основателю. Если будет что-то ещё — пишите.",
    "en": "🙏 Thanks! Your feedback reached the founder. Anything else — just write.",
}
PLACEHOLDER = {"uz": "Fikringizni yozing…", "ru": "Напишите ваш отзыв…", "en": "Write your feedback…"}


def request_markup(lang: str) -> ForceReply:
    """Telegram javob maydonini darhol ochadi: foydalanuvchi shunchaki yozadi va yuboradi."""
    return ForceReply(input_field_placeholder=PLACEHOLDER.get(lang, PLACEHOLDER["uz"]))


def is_feedback_reply(message: Message) -> bool:
    r = message.reply_to_message
    return bool(r and r.from_user and r.from_user.is_bot and (r.text or "").startswith(MARK) and message.text)


@router.message(F.text, F.reply_to_message, is_feedback_reply)
async def handle_feedback_reply(message: Message):
    u = message.from_user
    who = html.escape(u.full_name or "—") + (f" (@{u.username})" if u.username else "") + f" · id {u.id}"
    note = f"💬 <b>Fikr</b> — {who}:\n\n{html.escape(message.text[:3500])}"
    for admin in admin_ids():
        try:
            await message.bot.send_message(admin, note)
        except Exception as exc:  # admin botni bloklagan bo'lsa ham foydalanuvchiga javob qaytsin
            log.warning("feedback forward to %s failed: %s", admin, exc)
    lang = u.language_code if u.language_code in THANKS else "uz"
    await message.answer(THANKS[lang])
