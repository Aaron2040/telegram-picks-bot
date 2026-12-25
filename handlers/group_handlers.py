# handlers/group_handlers.py
# Maneja eventos del grupo: bienvenida automática a nuevos miembros

import logging

from telegram import Update, InlineKeyboardMarkup, ChatMemberUpdated
from utils.buttons import inline_button
from telegram.ext import ContextTypes
from telegram.constants import ChatMemberStatus

import database
from config import ADMIN_CHAT_ID, GENERAL_CHANNEL_ID
from utils.i18n import get_string, LANGUAGES

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Helper: ¿El update es una entrada al grupo general?
# ──────────────────────────────────────────────

def _member_joined(update: ChatMemberUpdated) -> bool:
    """Retorna True si el miembro pasó de no-miembro a miembro."""
    old_status = update.old_chat_member.status if update.old_chat_member else None
    new_status = update.new_chat_member.status if update.new_chat_member else None
    left_statuses = {ChatMemberStatus.LEFT, ChatMemberStatus.BANNED}
    joined_statuses = {ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER}
    return old_status in left_statuses and new_status in joined_statuses


# ──────────────────────────────────────────────
# Handler: Nuevo miembro en el grupo general
# ──────────────────────────────────────────────

async def handle_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Detecta cuando un usuario nuevo entra al grupo general.
    Envía un mensaje de bienvenida en el grupo mencionando al usuario,
    con un botón deep-link para configurar idioma/país en DM con el bot.
    """
    chat_member_update = update.chat_member
    if chat_member_update is None:
        return

    # Solo actuar en el grupo general configurado
    chat_id = chat_member_update.chat.id
    if GENERAL_CHANNEL_ID != 0 and chat_id != GENERAL_CHANNEL_ID:
        return

    # Solo cuando es una entrada (no cuando sale, o cambia de rol)
    if not _member_joined(chat_member_update):
        return

    new_user = chat_member_update.new_chat_member.user
    if new_user.is_bot:
        return  # Ignorar bots

    # Registrar al usuario en la BD
    await database.register_user(new_user.id, new_user.username)

    bot_username = context.bot.username
    deep_link = f"https://t.me/{bot_username}?start=setup"

    # Mensaje de bienvenida multiidioma (texto base en los 5 idiomas)
    welcome_text = (
        f"👋 ¡Bienvenido/Welcome, [{new_user.first_name}](tg://user?id={new_user.id})!\n\n"
        f"🌍 Para recibir los picks en *tu idioma* y configurar tu región,\n"
        f"por favor configura tu perfil con el bot:\n\n"
        f"🗣️ _To receive picks in your language, please set up your profile:_"
    )

    keyboard = InlineKeyboardMarkup([
        [inline_button(
            "⚙️ Configurar idioma / Set language",
            url=deep_link
        )],
    ])

    try:
        await context.bot.send_message(
            chat_id=chat_id,
            text=welcome_text,
            parse_mode="Markdown",
            reply_markup=keyboard,
        )
        logger.info(f"✅ Bienvenida enviada a user_id={new_user.id} (@{new_user.username}) en grupo {chat_id}")
    except Exception as e:
        logger.warning(f"No se pudo enviar bienvenida a user_id={new_user.id}: {e}")
