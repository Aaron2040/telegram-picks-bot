# handlers/group_pick_callbacks.py
# Callbacks para picks publicados en el Grupo General.
# Cada botón genera una respuesta INDIVIDUAL para el usuario que lo presiona
# mediante popups (show_alert=True) o mensajes privados.
# Escala perfectamente con miles de usuarios simultáneos.

import logging

from telegram import Update, InlineKeyboardMarkup
from utils.buttons import inline_button
from telegram.ext import ContextTypes

import database
from utils.kelly import suggest_bets
from utils.i18n import (
    get_string,
    get_bookmakers_for_country,
    translate_text,
    COUNTRIES,
)

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Callback: Traducción del pick al idioma del usuario
# ──────────────────────────────────────────────

async def callback_group_pick_translate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Envía al usuario un DM con el pick traducido a su idioma.
    El popup avisa que el mensaje fue enviado por privado.
    """
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    if user is None:
        return

    user_data = await database.get_user(user.id)
    if not user_data:
        await database.register_user(user.id, user.username)
        user_data = await database.get_user(user.id)

    lang = user_data["language"] if user_data else "en"

    # Extraer pick_id del callback_data: "group_pick_translate_{pick_id}"
    pick_id_str = query.data.replace("group_pick_translate_", "")
    try:
        pick_id = int(pick_id_str)
    except ValueError:
        await query.answer("❌ Error interno.", show_alert=True)
        return

    pick = await database.get_pick(pick_id)
    if not pick:
        await query.answer("⚠️ Pick no encontrado.", show_alert=True)
        return

    # Traducir descripción al idioma del usuario
    translated_desc = await translate_text(pick["description"], lang)

    result_icon = {"win": "✅", "loss": "❌", None: "⏳"}.get(pick["result"], "❓")
    result_label = get_string(lang, "pick_status_win" if pick["result"] == "win"
                              else "pick_status_loss" if pick["result"] == "loss"
                              else "pick_status_pending")

    msg = (
        f"{get_string(lang, 'pick_new_header')}\n"
        f"{'━' * 22}\n\n"
        f"📋 {translated_desc}\n\n"
        f"{get_string(lang, 'pick_odds_conf', odds=pick['odds'], confidence=pick['confidence'])}\n"
        f"{result_icon} {result_label}\n"
        f"{'━' * 22}\n"
        f"_Pick #{pick_id}_"
    )

    # Intentar enviar por DM privado
    try:
        await context.bot.send_message(
            chat_id=user.id,
            text=msg,
            parse_mode="Markdown",
        )
        # Notificar al usuario con un popup que le llegó el DM
        popup_texts = {
            "en": "📩 Pick sent to your DM in English!",
            "es": "📩 ¡Pick enviado a tu DM en Español!",
            "pt": "📩 Palpite enviado no seu DM em Português!",
            "fr": "📩 Pronostic envoyé en DM en Français !",
            "de": "📩 Tipp auf Deutsch per DM gesendet!",
        }
        await query.answer(popup_texts.get(lang, "📩 Pick sent to your DM!"), show_alert=True)
    except Exception:
        # Si no puede hacer DM (usuario nunca inició el bot), mostrar popup corto
        short_msg = f"📋 {translated_desc[:120]}\n📊 @{pick['odds']:.2f} | Conf: {pick['confidence']:.0f}%"
        await query.answer(short_msg, show_alert=True)


# ──────────────────────────────────────────────
# Callback: Casas de apuestas según país del usuario
# ──────────────────────────────────────────────

async def callback_group_pick_bookmakers(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Muestra en popup las casas de apuestas disponibles para el país del usuario.
    Si el usuario no tiene país configurado, redirige al bot para configurarlo.
    """
    query = update.callback_query

    user = update.effective_user
    if user is None:
        await query.answer()
        return

    user_data = await database.get_user(user.id)
    if not user_data:
        await database.register_user(user.id, user.username)
        user_data = await database.get_user(user.id)

    lang = user_data["language"] if user_data else "en"
    country = user_data["country"] if user_data else "OTHER"

    bookmakers = get_bookmakers_for_country(country)[:4]
    country_info = COUNTRIES.get(country, COUNTRIES["OTHER"])

    if not bookmakers:
        no_bm_msgs = {
            "en": f"⚠️ No bookmakers registered for {country_info['name']}.\nConfigure your country in the bot (/start).",
            "es": f"⚠️ No hay casas registradas para {country_info['name']}.\nConfigura tu país en el bot (/start).",
            "pt": f"⚠️ Sem casas para {country_info['name']}.\nConfigura seu país no bot (/start).",
            "fr": f"⚠️ Aucun bookmaker pour {country_info['name']}.\nConfigurez votre pays dans le bot (/start).",
            "de": f"⚠️ Keine Buchmacher für {country_info['name']}.\nLand im Bot konfigurieren (/start).",
        }
        await query.answer(no_bm_msgs.get(lang, no_bm_msgs["en"]), show_alert=True)
        return

    # Construir texto del popup con las casas disponibles
    header = {
        "en": f"🏦 Bookmakers for {country_info['flag']} {country_info['name']}:",
        "es": f"🏦 Casas para {country_info['flag']} {country_info['name']}:",
        "pt": f"🏦 Casas para {country_info['flag']} {country_info['name']}:",
        "fr": f"🏦 Bookmakers pour {country_info['flag']} {country_info['name']} :",
        "de": f"🏦 Buchmacher für {country_info['flag']} {country_info['name']}:",
    }
    bm_lines = "\n".join([f"🔗 {bm['name']}" for bm in bookmakers])
    popup_text = f"{header.get(lang, header['en'])}\n\n{bm_lines}"

    await query.answer(popup_text, show_alert=True)

    # Además, enviar mensaje en el chat con botones de links clicables
    # (los popups no soportan URLs clickeables)
    rows = [[inline_button(f"🔗 {bm['name']}", url=bm["url"])] for bm in bookmakers]
    header_texts = {
        "en": f"🏦 *Bookmakers for {country_info['flag']} {country_info['name']}*\n_Click to open:_",
        "es": f"🏦 *Casas de apuestas: {country_info['flag']} {country_info['name']}*\n_Toca para abrir:_",
        "pt": f"🏦 *Casas para {country_info['flag']} {country_info['name']}*\n_Toque para abrir:_",
        "fr": f"🏦 *Bookmakers: {country_info['flag']} {country_info['name']}*\n_Cliquer pour ouvrir:_",
        "de": f"🏦 *Buchmacher: {country_info['flag']} {country_info['name']}*\n_Klicken zum Öffnen:_",
    }
    try:
        await context.bot.send_message(
            chat_id=user.id,
            text=header_texts.get(lang, header_texts["en"]),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(rows),
        )
    except Exception:
        pass  # Silencioso si no se puede enviar DM


# ──────────────────────────────────────────────
# Callback: Sugerencia Kelly personalizada (popup)
# ──────────────────────────────────────────────

async def callback_group_pick_kelly(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Calcula y muestra la sugerencia Kelly personalizada para la banca del usuario.
    Responde con un popup visible SOLO para el usuario que presionó el botón.
    Funciona para miles de usuarios simultáneos.
    """
    query = update.callback_query

    user = update.effective_user
    if user is None:
        await query.answer()
        return

    user_data = await database.get_user(user.id)
    if not user_data:
        await database.register_user(user.id, user.username)
        await query.answer("⚙️ First use /start to set up your profile.", show_alert=True)
        return

    lang = user_data["language"]

    if not user_data["bankroll_set"] or not user_data["current_bankroll"]:
        no_bankroll_msgs = {
            "en": "⚙️ You haven't set up your bankroll yet.\nOpen the bot (/start) → Set up Bankroll",
            "es": "⚙️ No tienes banca configurada.\nAbre el bot (/start) → Configurar mi Banca",
            "pt": "⚙️ Você não configurou sua banca.\nAbra o bot (/start) → Configurar Banca",
            "fr": "⚙️ Vous n'avez pas configuré votre capital.\nOuvrez le bot (/start) → Configurer Capital",
            "de": "⚙️ Sie haben keine Bankroll eingerichtet.\nÖffnen Sie den Bot (/start) → Bankroll Einrichten",
        }
        await query.answer(no_bankroll_msgs.get(lang, no_bankroll_msgs["en"]), show_alert=True)
        return

    # Extraer pick_id
    pick_id_str = query.data.replace("group_pick_kelly_", "")
    try:
        pick_id = int(pick_id_str)
    except ValueError:
        await query.answer("❌ Error interno.", show_alert=True)
        return

    pick = await database.get_pick(pick_id)
    if not pick:
        await query.answer("⚠️ Pick no encontrado.", show_alert=True)
        return

    bankroll = user_data["current_bankroll"]
    sym = user_data["currency_symbol"]
    code = user_data["currency_code"]

    analysis = suggest_bets(bankroll, pick["odds"], pick["confidence"])
    s = analysis.suggestions

    kelly_msgs = {
        "en": (
            f"📊 Kelly Suggestion — Pick #{pick_id}\n"
            f"💰 Your bankroll: {sym}{bankroll:,.2f} {code}\n\n"
            f"🟢 Low:    {sym}{s['bajo'].amount:,.2f} ({s['bajo'].pct_of_bankroll:.1f}%)\n"
            f"🟡 Medium: {sym}{s['medio'].amount:,.2f} ({s['medio'].pct_of_bankroll:.1f}%)\n"
            f"🔴 High:   {sym}{s['alto'].amount:,.2f} ({s['alto'].pct_of_bankroll:.1f}%)\n\n"
            f"📈 EV: {'+' if analysis.expected_value >= 0 else ''}{analysis.expected_value*100:.1f}%"
        ),
        "es": (
            f"📊 Sugerencia Kelly — Pick #{pick_id}\n"
            f"💰 Tu banca: {sym}{bankroll:,.2f} {code}\n\n"
            f"🟢 Bajo:  {sym}{s['bajo'].amount:,.2f} ({s['bajo'].pct_of_bankroll:.1f}%)\n"
            f"🟡 Medio: {sym}{s['medio'].amount:,.2f} ({s['medio'].pct_of_bankroll:.1f}%)\n"
            f"🔴 Alto:  {sym}{s['alto'].amount:,.2f} ({s['alto'].pct_of_bankroll:.1f}%)\n\n"
            f"📈 EV: {'+' if analysis.expected_value >= 0 else ''}{analysis.expected_value*100:.1f}%"
        ),
        "pt": (
            f"📊 Sugestão Kelly — Pick #{pick_id}\n"
            f"💰 Sua banca: {sym}{bankroll:,.2f} {code}\n\n"
            f"🟢 Baixo:  {sym}{s['bajo'].amount:,.2f} ({s['bajo'].pct_of_bankroll:.1f}%)\n"
            f"🟡 Médio:  {sym}{s['medio'].amount:,.2f} ({s['medio'].pct_of_bankroll:.1f}%)\n"
            f"🔴 Alto:   {sym}{s['alto'].amount:,.2f} ({s['alto'].pct_of_bankroll:.1f}%)\n\n"
            f"📈 EV: {'+' if analysis.expected_value >= 0 else ''}{analysis.expected_value*100:.1f}%"
        ),
        "fr": (
            f"📊 Conseil Kelly — Pick #{pick_id}\n"
            f"💰 Votre capital: {sym}{bankroll:,.2f} {code}\n\n"
            f"🟢 Faible:  {sym}{s['bajo'].amount:,.2f} ({s['bajo'].pct_of_bankroll:.1f}%)\n"
            f"🟡 Moyen:   {sym}{s['medio'].amount:,.2f} ({s['medio'].pct_of_bankroll:.1f}%)\n"
            f"🔴 Élevé:   {sym}{s['alto'].amount:,.2f} ({s['alto'].pct_of_bankroll:.1f}%)\n\n"
            f"📈 EV: {'+' if analysis.expected_value >= 0 else ''}{analysis.expected_value*100:.1f}%"
        ),
        "de": (
            f"📊 Kelly-Empfehlung — Pick #{pick_id}\n"
            f"💰 Bankroll: {sym}{bankroll:,.2f} {code}\n\n"
            f"🟢 Niedrig:  {sym}{s['bajo'].amount:,.2f} ({s['bajo'].pct_of_bankroll:.1f}%)\n"
            f"🟡 Mittel:   {sym}{s['medio'].amount:,.2f} ({s['medio'].pct_of_bankroll:.1f}%)\n"
            f"🔴 Hoch:     {sym}{s['alto'].amount:,.2f} ({s['alto'].pct_of_bankroll:.1f}%)\n\n"
            f"📈 EV: {'+' if analysis.expected_value >= 0 else ''}{analysis.expected_value*100:.1f}%"
        ),
    }

    popup_text = kelly_msgs.get(lang, kelly_msgs["en"])
    await query.answer(popup_text, show_alert=True)
