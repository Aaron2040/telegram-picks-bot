"""Demo entry point, separate from paid picks and subscription callbacks."""
import os
from urllib.parse import urlsplit

from telegram import InlineKeyboardMarkup, WebAppInfo
from utils.buttons import inline_button
import database


def preview_url(country):
    host = urlsplit(os.environ.get("WEBAPP_URL",""))
    if host.scheme!="https" or not host.hostname or not host.hostname.endswith(".ngrok-free.dev"):
        raise ValueError("Falta la URL de prueba HTTPS")
    code = (country or "").lower()
    region = code if code in ("pe","es","mx") else "other"
    return f"https://{host.hostname}/?pick=live1&region={region}"


async def start(update,context):
    if update.effective_chat.type!="private":
        return
    user = await database.get_user(update.effective_user.id) or {}
    from handlers.registries import panel
    _,official = panel(user)
    button = inline_button("Abrir jugada de prueba", web_app=WebAppInfo(
        url=preview_url(user.get("country"))))
    await update.effective_message.reply_text(
        "🧪 Live Bets · Atlético Norte – Deportivo Sur\n"
        "Partido ficticio. Créditos de prueba guardados en este dispositivo. Sin pagos ni apuestas reales.",
        reply_markup=InlineKeyboardMarkup([[button],*(official.inline_keyboard if official else ())]))

