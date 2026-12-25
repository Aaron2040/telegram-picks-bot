# handlers/bankroll_handlers.py
# ConversationHandler para Onboarding (País, Idioma y Banca)

import logging
from telegram import Update, ReplyKeyboardRemove
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)

import database
from utils.i18n import (
    COUNTRIES,
    LANGUAGES,
    get_string,
    build_country_keyboard,
    build_language_keyboard,
)

logger = logging.getLogger(__name__)

# Estados del ConversationHandler
ASK_COUNTRY = 0
ASK_BANKROLL = 1


# ──────────────────────────────────────────────
# Paso 1: Entrada al onboarding / Selección de País
# ──────────────────────────────────────────────

async def start_onboarding(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Punto de entrada al registro / onboarding.
    Pregunta primero el País de Origen.
    """
    user = update.effective_user
    if user is None:
        return ConversationHandler.END

    await database.register_user(user.id, user.username)
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "en"

    text = get_string(lang, "select_country_title")
    keyboard = build_country_keyboard()

    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)
    else:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=keyboard)

    return ASK_COUNTRY


# ──────────────────────────────────────────────
# Callback: Selección de País → Pasar a Banca
# ──────────────────────────────────────────────

async def receive_country_choice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    country_code = query.data.replace("set_country_", "")
    from utils.i18n import get_language_for_country
    
    country_info = COUNTRIES.get(country_code, COUNTRIES["OTHER"])
    lang_code = get_language_for_country(country_code)

    user = update.effective_user
    await database.update_user_preferences(
        user_id=user.id,
        country=country_code,
        language=lang_code,
        currency_code=country_info["currency_code"],
        currency_symbol=country_info["currency_symbol"],
    )

    user_data = await database.get_user(user.id)
    cur_symbol = country_info["currency_symbol"]
    cur_code = country_info["currency_code"]

    confirm_msg = get_string(
        lang_code,
        "country_set_confirm",
        country_name=country_info["name"],
        flag=country_info["flag"],
        currency_code=cur_code,
        currency_symbol=cur_symbol,
    )
    
    prompt = get_string(
        lang_code,
        "ask_bankroll_prompt",
        name=user.first_name,
        currency_code=cur_code,
        currency_symbol=cur_symbol,
    )

    text = f"{confirm_msg}\n\n{prompt}"

    await query.edit_message_text(text, parse_mode="Markdown")
    return ASK_BANKROLL





# ──────────────────────────────────────────────
# Entrada directa a Configurar Banca (Comando / Botón)
# ──────────────────────────────────────────────

async def start_bankroll_setup(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    if user is None:
        return ConversationHandler.END

    user_data = await database.get_user(user.id)
    if not user_data:
        await database.register_user(user.id, user.username)
        user_data = await database.get_user(user.id)

    lang = user_data["language"]
    cur_symbol = user_data["currency_symbol"]
    cur_code = user_data["currency_code"]

    prompt = get_string(
        lang,
        "ask_bankroll_prompt",
        name=user.first_name,
        currency_code=cur_code,
        currency_symbol=cur_symbol,
    )

    if update.callback_query:
        await update.callback_query.answer()
        message = update.callback_query.message
        if message.photo or message.video:
            await message.reply_text(prompt, parse_mode="Markdown")
        else:
            await update.callback_query.edit_message_text(prompt, parse_mode="Markdown")
    else:
        await update.message.reply_text(prompt, parse_mode="Markdown")

    return ASK_BANKROLL


# ──────────────────────────────────────────────
# Recepción de Banca
# ──────────────────────────────────────────────

async def receive_bankroll(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    text = update.message.text.strip().replace(",", ".")

    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "en"
    cur_symbol = user_data["currency_symbol"] if user_data else "$"
    cur_code = user_data["currency_code"] if user_data else "USD"

    # Validar número positivo
    try:
        amount = float(text)
        if amount <= 0 or amount > 10_000_000:
            raise ValueError()
    except ValueError:
        err_msg = get_string(lang, "invalid_bankroll_number")
        await update.message.reply_text(err_msg, parse_mode="Markdown")
        return ASK_BANKROLL

    # Guardar en la BD
    await database.set_bankroll(user.id, amount)

    from config import ADMIN_CHAT_ID
    is_admin_user = (user.id == ADMIN_CHAT_ID)

    from handlers.user_handlers import build_welcome_menu, get_general_channel_invite_link
    general_link = await get_general_channel_invite_link(context)
    keyboard = build_welcome_menu(bankroll_set=True, lang=lang, is_admin=is_admin_user, general_invite_link=general_link)

    success_msg = get_string(
        lang,
        "bankroll_set_success",
        amount=amount,
        currency_symbol=cur_symbol,
        currency_code=cur_code,
    )

    await update.message.reply_text(
        success_msg,
        parse_mode="Markdown",
        reply_markup=keyboard,
    )

    logger.info(f"✅ Banca configurada: user_id={user.id}, monto={cur_symbol}{amount} ({cur_code})")
    return ConversationHandler.END


# ──────────────────────────────────────────────
# Cancelar onboarding
# ──────────────────────────────────────────────

async def cancel_onboarding(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    user_data = await database.get_user(user.id) if user else None
    lang = user_data["language"] if user_data else "en"

    await update.message.reply_text(
        "ℹ️ Configuration cancelled. You can configure it anytime using /menu.",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove(),
    )

    if user:
        from handlers.user_handlers import build_welcome_menu, get_general_channel_invite_link
        from config import ADMIN_CHAT_ID
        is_admin_user = (user.id == ADMIN_CHAT_ID)
        bankroll_set = user_data["bankroll_set"] if user_data else False
        general_link = await get_general_channel_invite_link(context)
        keyboard = build_welcome_menu(bankroll_set=bankroll_set, lang=lang, is_admin=is_admin_user, general_invite_link=general_link)
        await update.message.reply_text(
            "📌 *Menu*:",
            parse_mode="Markdown",
            reply_markup=keyboard,
        )

    return ConversationHandler.END


# ──────────────────────────────────────────────
# Fábrica del ConversationHandler
# ──────────────────────────────────────────────

def build_bankroll_conversation() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CommandHandler("configurar_banca", start_bankroll_setup),
            CallbackQueryHandler(start_bankroll_setup, pattern="^menu_configurar_banca$"),
        ],
        states={
            ASK_BANKROLL: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_bankroll),
            ],
        },
        fallbacks=[
            CommandHandler("cancelar", cancel_onboarding),
        ],
        conversation_timeout=600,
        name="bankroll_setup",
        persistent=False,
    )
