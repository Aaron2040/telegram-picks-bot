# handlers/user_handlers.py
# Menú interactivo principal y flujos para el usuario final con soporte Multi-Idioma y Multi-Moneda

import logging
from telegram import Update, InlineKeyboardMarkup
from utils.buttons import inline_button
from telegram.ext import ContextTypes, ConversationHandler

import database
from utils.i18n import (
    COUNTRIES,
    LANGUAGES,
    get_string,
    build_country_keyboard,
    build_language_keyboard,
    build_settings_keyboard,
)

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Construcción del menú principal localizado
# ──────────────────────────────────────────────

async def get_general_channel_invite_link(context: ContextTypes.DEFAULT_TYPE) -> str:
    """Retorna el invite link del canal general LuckyBoy (desde config o autogenerado)."""
    from config import GENERAL_CHANNEL_INVITE_LINK, GENERAL_CHANNEL_ID
    if GENERAL_CHANNEL_INVITE_LINK:
        return GENERAL_CHANNEL_INVITE_LINK
    
    if GENERAL_CHANNEL_ID == 0:
        return ""
        
    # Intentar generar enlace dinámico y guardarlo en bot_data
    if "general_invite_link" in context.bot_data:
        return context.bot_data["general_invite_link"]
        
    try:
        link_obj = await context.bot.create_chat_invite_link(
            chat_id=GENERAL_CHANNEL_ID,
            name="LuckyBoy-General"
        )
        context.bot_data["general_invite_link"] = link_obj.invite_link
        return link_obj.invite_link
    except Exception as e:
        logger.warning(f"No se pudo generar invite link para el canal general: {e}")
        return ""


async def get_livepicks_vip_invite_link(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Genera un invite link dinámico de un solo uso para el canal VIP LivePicks."""
    from config import LIVEPICKS_CHANNEL_ID
    if LIVEPICKS_CHANNEL_ID == 0:
        return ""
    try:
        invite_link = await context.bot.create_chat_invite_link(
            chat_id=LIVEPICKS_CHANNEL_ID,
            member_limit=1,
            name=f"Premium-{user_id}"
        )
        return invite_link.invite_link
    except Exception as e:
        logger.warning(f"No se pudo generar invite link para el canal VIP LivePicks: {e}")
        return ""


def build_welcome_menu(
    bankroll_set: bool,
    lang: str = "en",
    is_admin: bool = False,
    general_invite_link: str = "",
    country: str = "OTHER",
) -> InlineKeyboardMarkup:
    rows = []

    # 🌐 Selección de País e Idioma (siempre visible)
    rows.append([
        inline_button(get_string(lang, "btn_select_country_lang"), callback_data="menu_select_country_lang")
    ])

    # ⭐ Acceso a LivePicks + 📢 Canal General LuckyBoy
    lp_btn = inline_button(get_string(lang, "btn_livepicks_access"), callback_data="menu_livepicks_info")
    if general_invite_link:
        chan_btn = inline_button("📢 LuckyGuy", url=general_invite_link)
    else:
        chan_btn = inline_button("📢 LuckyGuy", callback_data="menu_luckyboy_no_link")
    rows.append([lp_btn, chan_btn])

    # 🏦 Configurar Banca / Mi Banca
    if bankroll_set:
        rows.append([
            inline_button(get_string(lang, "menu_my_bankroll"), callback_data="menu_mi_banca"),
            inline_button(get_string(lang, "menu_update_bankroll"), callback_data="menu_configurar_banca"),
        ])
        rows.append([
            inline_button(get_string(lang, "menu_my_template"), callback_data="menu_mi_plantilla"),
        ])
    else:
        rows.append([
            inline_button(get_string(lang, "menu_set_bankroll"), callback_data="menu_configurar_banca"),
        ])

    # 📋 Picks Recientes & ℹ️ Cómo funciona
    rows.append([
        inline_button(get_string(lang, "menu_recent_picks"), callback_data="menu_picks_recientes"),
        inline_button(get_string(lang, "menu_help"), callback_data="menu_ayuda"),
    ])

    # Ajustes rápidos
    rows.append([
        inline_button(get_string(lang, "menu_settings"), callback_data="menu_settings"),
    ])

    if is_admin:
        rows.append([inline_button("━━━ Panel Admin ━━━", callback_data="noop")])
        rows.append([
            inline_button("📤 Nuevo Pick", callback_data="menu_admin_nuevo_pick"),
            inline_button("📊 Estadísticas", callback_data="menu_admin_stats"),
        ])
        rows.append([
            inline_button("✅ Registrar Resultado", callback_data="menu_admin_resultado"),
        ])

    return InlineKeyboardMarkup(rows)


def build_back_button(lang: str = "en") -> InlineKeyboardMarkup:
    """Botón para volver al menú principal."""
    return InlineKeyboardMarkup([
        [inline_button(get_string(lang, "menu_back"), callback_data="menu_principal")]
    ])


# ──────────────────────────────────────────────
# /start — LuckyGuy en privado y enlaces con destino específico
# ──────────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    chat = update.effective_chat
    if not user or user.is_bot or not chat or chat.type != "private" or chat.id != user.id:
        return ConversationHandler.END

    from handlers import lucky
    arg = context.args[0] if context.args else ""
    if arg == "registros":
        from handlers.registries import show
        await show(update, context)
    elif arg == "demo_live1":
        from handlers.live_preview import start
        await start(update, context)
    elif arg in ("luckyguy", "setup"):
        await lucky.private_start(update, context)
    else:
        await database.register_user(user.id, user.username)
        if arg == "luckyjoin":
            await lucky.join_menu(update, context, await database.get_user(user.id))
        elif arg == "livepicks":
            await callback_livepicks_info(update, context)
        else:
            await lucky.private_start(update, context, direct=True)
    return ConversationHandler.END


# ──────────────────────────────────────────────
# /menu — Reabre el menú desde cualquier punto
# ──────────────────────────────────────────────

async def cmd_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await cmd_start(update, context)


# ──────────────────────────────────────────────
# Callbacks del Menú Principal
# ──────────────────────────────────────────────

async def callback_menu_principal(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    if not user_data:
        return

    lang = user_data["language"]
    bankroll_set = user_data["bankroll_set"]

    from config import ADMIN_CHAT_ID
    is_admin_user = (user.id == ADMIN_CHAT_ID)

    general_link = await get_general_channel_invite_link(context)
    rules_text = get_string(lang, "welcome_rules_text")
    keyboard = build_welcome_menu(bankroll_set, lang=lang, is_admin=is_admin_user, general_invite_link=general_link)

    try:
        # Intentar editar caption del mensaje (si era foto)
        await query.edit_message_caption(caption=rules_text, parse_mode="Markdown", reply_markup=keyboard)
    except Exception:
        try:
            # Fallback a texto normal
            await query.edit_message_text(rules_text, parse_mode="Markdown", reply_markup=keyboard)
        except Exception:
            # Si todo falla, enviar mensaje nuevo
            await query.message.reply_text(rules_text, parse_mode="Markdown", reply_markup=keyboard)


async def callback_mi_banca(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    show = query.message.reply_text if query.message.photo or query.message.video else query.edit_message_text
    user = update.effective_user
    user_data = await database.get_user(user.id)
    if not user_data:
        return

    lang = user_data["language"]
    cur_sym = user_data["currency_symbol"]
    cur_code = user_data["currency_code"]

    if not user_data["bankroll_set"]:
        await show(
            get_string(lang, "err_bankroll_not_set"),
            parse_mode="Markdown",
            reply_markup=build_back_button(lang),
        )
        return

    perf = await database.get_user_performance(user.id)
    initial = user_data["initial_bankroll"]
    current = user_data["current_bankroll"]
    total_growth = ((current - initial) / initial * 100) if initial > 0 else 0.0

    roi = perf["roi"]
    roi_emoji = "🚀" if roi > 10 else ("📈" if roi > 0 else ("➡️" if roi == 0 else "📉"))

    text = (
        get_string(lang, "dashboard_title") +
        f"{'━' * 24}\n\n" +
        get_string(lang, "dashboard_initial", currency_symbol=cur_sym, initial=initial, currency_code=cur_code) +
        get_string(lang, "dashboard_current", currency_symbol=cur_sym, current=current, currency_code=cur_code) +
        get_string(lang, "dashboard_growth", growth_sign="+" if total_growth >= 0 else "", growth=total_growth) +
        f"{'━' * 24}\n" +
        get_string(lang, "dashboard_picks_history") +
        get_string(lang, "dashboard_received", received=perf['total_received']) +
        get_string(lang, "dashboard_settled", settled=perf['settled']) +
        get_string(lang, "dashboard_won", won=perf['wins']) +
        get_string(lang, "dashboard_lost", lost=perf['losses']) +
        get_string(lang, "dashboard_winrate", win_rate=perf['win_rate']) +
        f"{'━' * 24}\n" +
        get_string(lang, "dashboard_performance") +
        get_string(lang, "dashboard_roi", roi_emoji=roi_emoji, roi_sign="+" if roi >= 0 else "", roi=roi) +
        get_string(lang, "dashboard_profit", profit_sign="+" if perf['total_profit'] >= 0 else "", currency_symbol=cur_sym, profit=perf['total_profit'], currency_code=cur_code) +
        get_string(lang, "dashboard_wagered", currency_symbol=cur_sym, total_wagered=perf['total_wagered'], currency_code=cur_code) +
        f"{'━' * 24}"
    )

    await show(text, parse_mode="Markdown", reply_markup=build_back_button(lang))


async def callback_configurar_banca(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    from handlers.bankroll_handlers import start_bankroll_setup
    await start_bankroll_setup(update, context)


async def callback_picks_recientes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "en"

    picks = await database.get_recent_picks(8)

    if not picks:
        await query.edit_message_text(
            get_string(lang, "info_no_picks_published"),
            parse_mode="Markdown",
            reply_markup=build_back_button(lang),
        )
        return

    lines = [get_string(lang, "recent_picks_title")]
    for p in picks:
        result_icon = {"win": "✅", "loss": "❌", None: "⏳"}.get(p["result"], "❓")
        status_key = "pick_status_win" if p["result"] == "win" else "pick_status_loss" if p["result"] == "loss" else "pick_status_pending"
        result_label = get_string(lang, status_key)
        lines.append(
            get_string(lang, "recent_pick_item", id=p['id'], icon=result_icon, status=result_label, desc=p['description'][:40], odds=p['odds'], conf=p['confidence'])
        )

    await query.edit_message_text(
        "\n".join(lines),
        parse_mode="Markdown",
        reply_markup=build_back_button(lang),
    )


async def callback_ayuda(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "en"

    text = get_string(lang, "help_text")

    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=build_back_button(lang))


# ──────────────────────────────────────────────
# Menú de Ajustes y Cambios Directos
# ──────────────────────────────────────────────

async def callback_menu_settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    if not user_data:
        return

    lang = user_data["language"]
    country_code = user_data["country"]
    country_info = COUNTRIES.get(country_code, COUNTRIES["OTHER"])
    lang_info = LANGUAGES.get(lang, LANGUAGES["en"])

    text = get_string(
        lang,
        "settings_title",
        country_name=country_info["name"],
        flag=country_info["flag"],
        lang_name=lang_info["name"],
        currency_code=user_data["currency_code"],
        currency_symbol=user_data["currency_symbol"],
    )

    keyboard = build_settings_keyboard(lang)
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)


async def callback_settings_change_country(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "en"

    text = get_string(lang, "select_country_title")
    keyboard = build_country_keyboard()
    try:
        await query.edit_message_caption(caption=text, parse_mode="Markdown", reply_markup=keyboard)
    except Exception:
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)


async def callback_settings_change_language(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "en"

    text = get_string(lang, "select_language_title")
    keyboard = build_language_keyboard()
    try:
        await query.edit_message_caption(caption=text, parse_mode="Markdown", reply_markup=keyboard)
    except Exception:
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)


async def handle_direct_country_set(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    country_code = query.data.replace("set_country_", "")
    country_info = COUNTRIES.get(country_code, COUNTRIES["OTHER"])

    user = update.effective_user
    await database.update_user_preferences(
        user_id=user.id,
        country=country_code,
        currency_code=country_info["currency_code"],
        currency_symbol=country_info["currency_symbol"],
    )

    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "en"

    confirm_text = get_string(
        lang,
        "country_set_confirm",
        country_name=country_info["name"],
        flag=country_info["flag"],
        currency_code=country_info["currency_code"],
        currency_symbol=country_info["currency_symbol"],
    )
    
    prompt = get_string(lang, "select_language_title")
    text = f"{confirm_text}\n\n{prompt}"
    keyboard = build_language_keyboard()

    try:
        await query.edit_message_caption(caption=text, parse_mode="Markdown", reply_markup=keyboard)
    except Exception:
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)


async def handle_direct_lang_set(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    lang_code = query.data.replace("set_lang_", "")
    lang_info = LANGUAGES.get(lang_code, LANGUAGES["en"])

    user = update.effective_user
    await database.update_user_preferences(
        user_id=user.id,
        language=lang_code,
    )

    user_data = await database.get_user(user.id)

    confirm_text = get_string(
        lang_code,
        "language_set_confirm",
        lang_name=lang_info["name"],
        flag=lang_info["flag"],
    )

    from config import ADMIN_CHAT_ID
    is_admin_user = (user.id == ADMIN_CHAT_ID)
    general_link = await get_general_channel_invite_link(context)
    rules_text = get_string(lang_code, "welcome_rules_text")

    text = f"{confirm_text}\n\n{rules_text}"
    keyboard = build_welcome_menu(bankroll_set=user_data["bankroll_set"], lang=lang_code, is_admin=is_admin_user, general_invite_link=general_link)

    try:
        await query.edit_message_caption(caption=text, parse_mode="Markdown", reply_markup=keyboard)
    except Exception:
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)


# ──────────────────────────────────────────────
# Callbacks del Panel Admin
# ──────────────────────────────────────────────

async def callback_admin_nuevo_pick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "📤 *Crear Nuevo Pick*\n\n"
        "Usa el siguiente comando en el chat:\n\n"
        "`/nuevo_pick descripción | cuota | confianza`\n\n"
        "📌 *Ejemplo:*\n"
        "`/nuevo_pick Real Madrid - Gana | 1.85 | 62`\n\n"
        "_El bot calcula automáticamente las sugerencias Kelly traducidas para cada usuario._",
        parse_mode="Markdown",
        reply_markup=build_back_button("es"),
    )


async def callback_admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    stats = await database.get_stats()
    picks = await database.get_recent_picks(5)

    picks_text = ""
    if picks:
        picks_text = "\n\n📌 *Últimos picks:*\n"
        for p in picks:
            result_icon = {"win": "✅", "loss": "❌", None: "⏳"}.get(p["result"], "❓")
            picks_text += f"  #{p['id']} {result_icon} @{p['odds']:.2f} {p['description'][:25]}...\n"

    text = (
        f"📊 *Estadísticas del Sistema*\n"
        f"{'━' * 24}\n\n"
        f"👤 Usuarios registrados: *{stats['total_users']}*\n"
        f"💎 Con suscripción activa: *{stats['paid_users']}*\n"
        f"🏦 Con banca configurada: *{stats['with_bankroll']}*\n"
        f"💰 Banca promedio: *${stats['avg_bankroll']:,.2f}*"
        f"{picks_text}"
    )

    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=build_back_button("es"))


async def callback_admin_resultado(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    picks = await database.get_recent_picks(5)
    pendientes = [p for p in picks if p["result"] is None]

    pending_text = ""
    if pendientes:
        pending_text = "\n\n⏳ *Picks pendientes de resultado:*\n"
        for p in pendientes:
            pending_text += f"  *#{p['id']}* — {p['description'][:35]}...\n"
    else:
        pending_text = "\n\nℹ️ No hay picks pendientes de resultado."

    await query.edit_message_text(
        f"✅ *Registrar Resultado de Pick*\n\n"
        f"Usa el comando:\n"
        f"`/resultado <pick_id> <win|loss>`\n\n"
        f"📌 *Ejemplo:*\n"
        f"`/resultado 42 win`"
        f"{pending_text}",
        parse_mode="Markdown",
        reply_markup=build_back_button("es"),
    )


async def callback_noop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()


# ──────────────────────────────────────────────
# /mi_banca — Comando directo
# ──────────────────────────────────────────────

async def cmd_mi_banca(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None:
        return

    user_data = await database.get_user(user.id)
    if user_data is None:
        await update.message.reply_text(get_string("en", "err_user_not_found"))
        return

    lang = user_data["language"]
    cur_sym = user_data["currency_symbol"]
    cur_code = user_data["currency_code"]

    if not user_data["bankroll_set"]:
        await update.message.reply_text(
            get_string(lang, "err_bankroll_not_set"),
            parse_mode="Markdown",
        )
        return

    perf = await database.get_user_performance(user.id)
    initial = user_data["initial_bankroll"]
    current = user_data["current_bankroll"]
    total_growth = ((current - initial) / initial * 100) if initial > 0 else 0.0

    roi = perf["roi"]
    roi_emoji = "🚀" if roi > 10 else ("📈" if roi > 0 else ("➡️" if roi == 0 else "📉"))

    text = (
        get_string(lang, "dashboard_title") +
        f"{'━' * 24}\n\n" +
        get_string(lang, "dashboard_initial", currency_symbol=cur_sym, initial=initial, currency_code=cur_code) +
        get_string(lang, "dashboard_current", currency_symbol=cur_sym, current=current, currency_code=cur_code) +
        get_string(lang, "dashboard_growth", growth_sign="+" if total_growth >= 0 else "", growth=total_growth) +
        f"{'━' * 24}\n" +
        get_string(lang, "dashboard_picks_history") +
        get_string(lang, "dashboard_received", received=perf['total_received']) +
        get_string(lang, "dashboard_settled", settled=perf['settled']) +
        get_string(lang, "dashboard_won", won=perf['wins']) +
        get_string(lang, "dashboard_lost", lost=perf['losses']) +
        get_string(lang, "dashboard_winrate", win_rate=perf['win_rate']) +
        f"{'━' * 24}\n" +
        get_string(lang, "dashboard_performance") +
        get_string(lang, "dashboard_roi", roi_emoji=roi_emoji, roi_sign="+" if roi >= 0 else "", roi=roi) +
        get_string(lang, "dashboard_profit", profit_sign="+" if perf['total_profit'] >= 0 else "", currency_symbol=cur_sym, profit=perf['total_profit'], currency_code=cur_code) +
        get_string(lang, "dashboard_wagered", currency_symbol=cur_sym, total_wagered=perf['total_wagered'], currency_code=cur_code) +
        f"{'━' * 24}"
    )

    await update.message.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=build_back_button(lang),
    )


async def callback_livepicks_info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    if not user_data:
        return

    lang = user_data["language"]
    has_paid = user_data["has_paid"]

    from config import SUBSCRIPTION_PRICE_STARS
    text = get_string(lang, "livepicks_info_text", stars=SUBSCRIPTION_PRICE_STARS)

    if has_paid:
        invite_link = await get_livepicks_vip_invite_link(user.id, context)
        if invite_link:
            lp_btn = inline_button(get_string(lang, "join_livepicks_btn"), url=invite_link)
        else:
            lp_btn = inline_button("❌ Link Error", callback_data="noop")
        keyboard = InlineKeyboardMarkup([
            [lp_btn],
            [inline_button(get_string(lang, "menu_back"), callback_data="menu_principal")]
        ])
    else:
        keyboard = InlineKeyboardMarkup([
            [inline_button(get_string(lang, "live_subscribe_btn", stars=SUBSCRIPTION_PRICE_STARS), callback_data="live_pay")],
            [inline_button(get_string(lang, "menu_back"), callback_data="menu_principal")]
        ])

    try:
        await query.edit_message_caption(caption=text, parse_mode="Markdown", reply_markup=keyboard)
    except Exception:
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)


async def callback_luckyboy_no_link(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer("⚠️ Canal temporalmente no disponible. Contacta al administrador.", show_alert=True)


# ──────────────────────────────────────────────
# Callback Router Principal
# ──────────────────────────────────────────────

async def callback_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return

    data = query.data
    logger.debug(f"Callback recibido: {data}")

    if data == "menu_principal":
        await callback_menu_principal(update, context)
    elif data == "menu_mi_banca":
        await callback_mi_banca(update, context)
    elif data == "menu_configurar_banca":
        await callback_configurar_banca(update, context)
    elif data == "menu_picks_recientes":
        await callback_picks_recientes(update, context)
    elif data == "menu_ayuda":
        await callback_ayuda(update, context)
    elif data == "menu_settings":
        await callback_menu_settings(update, context)
    elif data == "menu_select_country_lang":
        await callback_settings_change_country(update, context)
    elif data == "menu_livepicks_info":
        await callback_livepicks_info(update, context)
    elif data == "menu_luckyboy_no_link":
        await callback_luckyboy_no_link(update, context)
    elif data == "settings_change_country":
        await callback_settings_change_country(update, context)
    elif data == "settings_change_language":
        await callback_settings_change_language(update, context)
    elif data.startswith("set_country_"):
        await handle_direct_country_set(update, context)
    elif data.startswith("set_lang_"):
        await handle_direct_lang_set(update, context)
    elif data == "menu_admin_nuevo_pick":
        await callback_admin_nuevo_pick(update, context)
    elif data == "menu_admin_stats":
        await callback_admin_stats(update, context)
    elif data == "menu_admin_resultado":
        await callback_admin_resultado(update, context)
    elif data == "noop":
        await callback_noop(update, context)
    # ── Sportbooks ──
    elif data == "menu_sportbooks":
        from handlers.sportbooks_handlers import callback_menu_sportbooks
        await callback_menu_sportbooks(update, context)
    elif data == "sb_select_country":
        from handlers.sportbooks_handlers import callback_sb_select_country
        await callback_sb_select_country(update, context)
    elif data.startswith("sb_country_"):
        from handlers.sportbooks_handlers import callback_sb_country
        await callback_sb_country(update, context)
    # ── Live Picks ──
    elif data == "menu_live":
        await callback_livepicks_info(update, context)
    elif data == "live_pay":
        from handlers.live_handlers import callback_live_pay
        await callback_live_pay(update, context)
    elif data == "menu_mi_plantilla":
        await cmd_mi_plantilla(update, context)


# ──────────────────────────────────────────────
# /mi_plantilla — Genera y envía Excel de banca
# ──────────────────────────────────────────────

async def cmd_mi_plantilla(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Genera un archivo Excel (.xlsx) personalizado con los datos de banca del usuario:
    - Hoja 1: Dashboard con KPIs (banca, ROI, win rate...)
    - Hoja 2: Tabla completa de picks recibidos con resultados
    - Hoja 3: Gráfico de evolución de banca

    El archivo se genera al momento con datos reales de la BD y se envía como documento.
    Para actualizar: vuelve a ejecutar /mi_plantilla.
    """
    import os
    from utils.excel_export import generate_bankroll_excel

    user = update.effective_user
    if user is None:
        return

    user_data = await database.get_user(user.id)
    if user_data is None:
        await database.register_user(user.id, user.username)
        user_data = await database.get_user(user.id)

    lang = user_data.get("language", "en")
    currency = user_data.get("currency_symbol", "$")

    if update.callback_query:
        await update.callback_query.answer()

    # Aviso de generación
    status_msg = await update.effective_message.reply_text(
        "⏳ *Generando tu plantilla de banca...*\n"
        "_Esto puede tardar unos segundos._",
        parse_mode="Markdown",
    )

    try:
        # Obtener historial y estadísticas
        picks_history = await database.get_user_picks_history(user.id)
        performance   = await database.get_user_performance(user.id)

        # Generar Excel en carpeta temporal del proyecto
        output_dir = os.path.join("tmp", "excel")
        filepath = await generate_bankroll_excel(
            user_data=user_data,
            performance=performance,
            picks_history=picks_history,
            output_dir=output_dir,
        )

        # Construir caption informativo
        roi = performance.get("roi", 0.0)
        wins = performance.get("wins", 0)
        losses = performance.get("losses", 0)
        roi_sign = "+" if roi >= 0 else ""

        caption = (
            f"📊 *Tu Plantilla de Banca — LuckyBot*\n"
            f"{'━' * 24}\n\n"
            f"💰 Banca actual: *{currency}{user_data.get('current_bankroll', 0):,.2f}*\n"
            f"📈 ROI Total: *{roi_sign}{roi:.2f}%*\n"
            f"✅ Ganados: *{wins}*  |  ❌ Perdidos: *{losses}*\n\n"
            f"{'━' * 24}\n"
            f"El archivo incluye 3 hojas: Dashboard, Picks Recibidos y Evolucion.\n"
            f"Para actualizar: presiona de nuevo el boton Descargar Plantilla."
        )

        # Enviar el archivo
        with open(filepath, "rb") as excel_file:
            await context.bot.send_document(
                chat_id=user.id,
                document=excel_file,
                filename=os.path.basename(filepath),
                caption=caption,
                parse_mode="Markdown",
            )

        await status_msg.delete()

        # Limpiar archivo temporal
        try:
            os.remove(filepath)
        except Exception:
            pass

    except RuntimeError as e:
        # openpyxl no instalado u otro error de runtime
        await status_msg.edit_text(
            f"❌ *Error al generar la plantilla:*\n`{e}`",
            parse_mode="Markdown",
        )
        logger.error(f"Error generando Excel para user_id={user.id}: {e}")
    except Exception as e:
        await status_msg.edit_text(
            "❌ *Ocurrió un error inesperado al generar tu plantilla.*\n"
            "_Por favor intenta de nuevo en unos momentos._",
            parse_mode="Markdown",
        )
        logger.error(f"Error inesperado en cmd_mi_plantilla user_id={user.id}: {e}")
