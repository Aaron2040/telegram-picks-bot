# handlers/sportbooks_handlers.py
# Módulo de casas de apuestas — detecta país del usuario y muestra menú interactivo multiidioma

import logging
from telegram import Update, InlineKeyboardMarkup
from utils.buttons import inline_button
from telegram.ext import ContextTypes

import database
from utils.i18n import get_string, get_bookmakers_for_country, COUNTRIES

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Helpers de teclados
# ──────────────────────────────────────────────

def build_sportbooks_list_keyboard(country_code: str, lang: str) -> InlineKeyboardMarkup:
    """Construye el teclado con las casas de apuestas del país indicado.
    Cada botón lleva directamente a la URL de registro de la casa."""
    bookmakers = get_bookmakers_for_country(country_code)
    rows = []
    for bm in bookmakers:
        rows.append([inline_button(f"🔗 {bm['name']}", url=bm["url"])])

    rows.append([
        inline_button(get_string(lang, "btn_change_country"), callback_data="sb_select_country"),
    ])
    rows.append([
        inline_button(get_string(lang, "menu_back"), callback_data="menu_principal"),
    ])
    return InlineKeyboardMarkup(rows)


def build_country_selection_keyboard(lang: str) -> InlineKeyboardMarkup:
    from handlers.lucky import country_page
    return country_page()[1]


# ──────────────────────────────────────────────
# Comando /casas — Entry point
# ──────────────────────────────────────────────

async def cmd_casas(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Detecta el país del usuario desde su configuración en BD y muestra las casas disponibles.
    Si no tiene país configurado, pide que seleccione un país manualmente.
    """
    user = update.effective_user
    if user is None:
        return

    user_data = await database.get_user(user.id)
    if user_data is None:
        await database.register_user(user.id, user.username)
        user_data = await database.get_user(user.id)

    lang = user_data["language"] if user_data else "en"
    country = user_data["country"] if user_data else "OTHER"

    if country:
        await _show_sportbooks_list(update, context, country, lang, is_callback=False)
    else:
        text = get_string(lang, "sb_select_country_title")
        keyboard = build_country_selection_keyboard(lang)
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=keyboard)


# ──────────────────────────────────────────────
# Helper: mostrar lista de casas de un país
# ──────────────────────────────────────────────

async def _show_sportbooks_list(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    country_code: str,
    lang: str,
    is_callback: bool = True,
) -> None:
    country_info = COUNTRIES.get(country_code, COUNTRIES["OTHER"])
    country_name = country_info["name"]
    flag = country_info["flag"]

    text = get_string(lang, "sb_list_country_title", country_name=country_name, flag=flag)
    from utils.lucky import VIDEOS
    text = f"🏛 {flag} {country_name}"
    if not get_bookmakers_for_country(country_code):
        text += "\n" + VIDEOS.get(lang, VIDEOS["en"])[-1]
    keyboard = build_sportbooks_list_keyboard(country_code, lang)

    if is_callback and update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)
    else:
        msg = update.message or (update.callback_query.message if update.callback_query else None)
        if msg:
            await msg.reply_text(text, parse_mode="Markdown", reply_markup=keyboard)


# ──────────────────────────────────────────────
# Callback: selección de país manual
# ──────────────────────────────────────────────

async def callback_sb_select_country(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Muestra el teclado de selección de país para las casas de apuestas."""
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "en"

    text = get_string(lang, "sb_select_country_title")
    keyboard = build_country_selection_keyboard(lang)
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)


async def callback_sb_country(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Usuario seleccionó un país manualmente para ver sus casas de apuestas."""
    query = update.callback_query
    await query.answer()

    country_code = query.data.replace("sb_country_", "")

    user = update.effective_user
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "en"

    await _show_sportbooks_list(update, context, country_code, lang, is_callback=True)


# ──────────────────────────────────────────────
# Callback menu_sportbooks (desde el menú principal)
# ──────────────────────────────────────────────

async def callback_menu_sportbooks(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Entry point desde el botón del menú principal."""
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    if user_data is None:
        return

    lang = user_data["language"]
    country = user_data["country"]

    if country:
        await _show_sportbooks_list(update, context, country, lang, is_callback=True)
    else:
        text = get_string(lang, "sb_select_country_title")
        keyboard = build_country_selection_keyboard(lang)
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)
