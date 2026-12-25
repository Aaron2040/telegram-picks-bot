import asyncio
import logging

from telegram import Update, InlineKeyboardMarkup
from utils.buttons import inline_button
from telegram.error import Forbidden, TelegramError
from telegram.ext import ContextTypes

import database
from config import ADMIN_CHAT_ID, GENERAL_CHANNEL_ID, SUBSCRIPTION_PRICE_STARS
from utils.kelly import suggest_bets, format_bankroll_suggestion, format_result_summary, RISK_LABELS
from utils.i18n import translate_text, get_string

logger = logging.getLogger(__name__)

CURRENCY = "$"


# ──────────────────────────────────────────────
# Helper: publicar en canal general
# ──────────────────────────────────────────────

async def _post_to_general_channel(
    bot,
    text: str,
    photo_file_id: str | None = None,
    reply_markup=None,
) -> None:
    """
    Publica un mensaje en el canal general.
    Si GENERAL_CHANNEL_ID == 0, no hace nada (silencioso).
    """
    if GENERAL_CHANNEL_ID == 0:
        return
    try:
        if photo_file_id:
            await bot.send_photo(
                chat_id=GENERAL_CHANNEL_ID,
                photo=photo_file_id,
                caption=text,
                parse_mode="Markdown",
                reply_markup=reply_markup,
            )
        else:
            await bot.send_message(
                chat_id=GENERAL_CHANNEL_ID,
                text=text,
                parse_mode="Markdown",
                reply_markup=reply_markup,
            )
    except TelegramError as e:
        logger.warning(f"No se pudo publicar en canal general: {e}")


# ──────────────────────────────────────────────
# Autorización
# ──────────────────────────────────────────────

def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_CHAT_ID

def admin_only(func):
    """Decorador asíncrono que rechaza el comando si el usuario no es admin."""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        if user is None or not is_admin(user.id):
            await update.message.reply_text("🚫 No tienes permiso para ejecutar este comando.")
            logger.warning(f"Intento no autorizado: user_id={getattr(user, 'id', 'unknown')} → {func.__name__}")
            return
        return await func(update, context)
    wrapper.__name__ = func.__name__
    return wrapper


# ──────────────────────────────────────────────
# /nuevo_pick — Pick estructurado con cálculo de Kelly
# ──────────────────────────────────────────────

@admin_only
async def cmd_nuevo_pick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Uso: /nuevo_pick descripción | cuota | confianza(%) [ | Casa1=URL1, Casa2=URL2 ]
    O bien enviar una foto con este comando en el comentario/caption.

    Ejemplo:
        /nuevo_pick Real Madrid vs Barcelona — Ambos marcan | 2.10 | 65 | Bet365=https://bet365.com, Codere=https://codere.es
    """
    raw = ""
    if context.args:
        raw = " ".join(context.args)
    elif update.message and update.message.caption:
        caption = update.message.caption.strip()
        if caption.startswith("/nuevo_pick"):
            raw = caption[len("/nuevo_pick"):].strip()
        else:
            raw = caption

    # Detectar si hay imagen
    photo_file_id = None
    if update.message and update.message.photo:
        photo_file_id = update.message.photo[-1].file_id

    parts = [p.strip() for p in raw.split("|")]

    if len(parts) not in (3, 4):
        await update.message.reply_text(
            "⚠️ *Formato incorrecto.* Usa:\n"
            "`/nuevo_pick descripción | cuota | confianza [ | Casa1=URL1, Casa2=URL2 ]`\n\n"
            "Ejemplo:\n"
            "`/nuevo_pick Real Madrid - Ambos marcar   | 2.10 | 65 | Bet365=https://bet365.com`\n\n"
            "📌 *Guía de confianza:*\n"
            "  50-55% → Estándar\n"
            "  56-65% → Buena\n"
            "  66-75% → Alta\n"
            "  76%+   → Muy alta\n\n"
            "_Para enviar una imagen, adjunta la foto y escribe el comando en el comentario._",
            parse_mode="Markdown",
        )
        return

    description = parts[0]

    try:
        odds = float(parts[1].replace(",", "."))
        confidence = float(parts[2].replace(",", "."))
        if odds <= 1.0:
            raise ValueError("Cuota debe ser > 1.0")
        if not (1 <= confidence <= 100):
            raise ValueError("Confianza debe estar entre 1 y 100")
    except ValueError as e:
        await update.message.reply_text(
            f"❌ Error en los datos: `{e}`\n\n"
            f"• La cuota debe ser un número mayor a 1.0 (ej: `2.10`)\n"
            f"• La confianza debe ser entre 1 y 100 (ej: `65`)",
            parse_mode="Markdown",
        )
        return

    # Parsear enlaces a casas de apuestas si existen
    bookmaker_links = {}
    if len(parts) == 4 and parts[3]:
        link_pairs = [lp.strip() for lp in parts[3].split(",") if lp.strip()]
        for lp in link_pairs:
            if "=" in lp:
                name, url = lp.split("=", 1)
                bookmaker_links[name.strip()] = url.strip()

    import json
    bookmaker_links_json = json.dumps(bookmaker_links) if bookmaker_links else None

    # Guardar pick en la BD
    pick_id = await database.save_pick(description, odds, confidence, photo_file_id, bookmaker_links_json)

    # Calcular preview para admin (con banca de ejemplo $1000)
    preview_analysis = suggest_bets(1000.0, odds, confidence)
    low_s = preview_analysis.suggestions["bajo"]
    mid_s = preview_analysis.suggestions["medio"]
    high_s = preview_analysis.suggestions["alto"]

    status_msg = await update.message.reply_text(
        f"📤 Publicando Pick #{pick_id} en el grupo...",
        parse_mode="Markdown",
    )

    # ── Construir mensaje del pick para el grupo general ──
    # El pick se publica en español (idioma del admin) con botones interactivos.
    # Cada usuario puede interactuar con su propio botón para ver:
    #   - La traducción a su idioma (DM)
    #   - Las casas de apuestas de su país (popup)
    #   - La sugerencia Kelly para su banca (popup)
    ev_str = f"{'+' if preview_analysis.expected_value >= 0 else ''}{preview_analysis.expected_value*100:.1f}%"

    group_text = (
        f"🏆 *NUEVO PICK #{pick_id}*\n"
        f"{'━' * 24}\n\n"
        f"📋 {description}\n\n"
        f"📊 Cuota: *{odds:.2f}*  |  Confianza: *{confidence:.0f}%*\n"
        f"📈 EV: *{ev_str}*\n\n"
        f"{'━' * 24}\n"
        f"👇 _Toca los botones para personalizar_"
    )

    # Botones interactivos del pick en el grupo
    bot_username = context.bot.username
    livepicks_url = f"https://t.me/{bot_username}?start=livepicks"

    pick_keyboard_rows = [
        [
            inline_button("🌐 Ver en mi idioma", callback_data=f"group_pick_translate_{pick_id}"),
            inline_button("🏦 Mi casa de apuestas", callback_data=f"group_pick_bookmakers_{pick_id}"),
        ],
        [
            inline_button("📊 Mi Kelly", callback_data=f"group_pick_kelly_{pick_id}"),
            inline_button(f"⭐ LivePicks VIP", url=livepicks_url),
        ],
    ]

    # No compartir operadores sin conocer la jurisdicción del lector.
    group_keyboard = InlineKeyboardMarkup(pick_keyboard_rows)

    # Publicar en el grupo general
    try:
        if photo_file_id:
            await context.bot.send_photo(
                chat_id=GENERAL_CHANNEL_ID,
                photo=photo_file_id,
                caption=group_text,
                parse_mode="Markdown",
                reply_markup=group_keyboard,
            )
        else:
            await context.bot.send_message(
                chat_id=GENERAL_CHANNEL_ID,
                text=group_text,
                parse_mode="Markdown",
                reply_markup=group_keyboard,
            )
        logger.info(f"✅ Pick #{pick_id} publicado en grupo general (ID: {GENERAL_CHANNEL_ID})")
    except TelegramError as e:
        logger.error(f"❌ No se pudo publicar en grupo general: {e}")
        await status_msg.edit_text(
            f"❌ Error publicando en el grupo: `{e}`\n\n"
            f"Verifica que el bot sea admin del grupo con permiso de enviar mensajes.",
            parse_mode="Markdown",
        )
        return

    # Resumen para el admin
    report = (
        f"✅ *Pick #{pick_id} publicado en el grupo*\n\n"
        f"📋 *{description}*\n"
        f"📊 Cuota: *{odds:.2f}* | Confianza: *{confidence:.0f}%*\n"
        f"📈 EV: *{ev_str}* | ROI esp: *{'+' if preview_analysis.long_term_roi >= 0 else ''}{preview_analysis.long_term_roi:.1f}%*\n\n"
        f"*Preview Kelly (banca $1,000):*\n"
        f"  🟢 Bajo:  ${low_s.amount:.2f} ({low_s.pct_of_bankroll:.1f}%)\n"
        f"  🟡 Medio: ${mid_s.amount:.2f} ({mid_s.pct_of_bankroll:.1f}%)\n"
        f"  🔴 Alto:  ${high_s.amount:.2f} ({high_s.pct_of_bankroll:.1f}%)\n\n"
        f"🌐 Usuarios pueden interactuar con los botones del mensaje en el grupo.\n\n"
        f"_Cuando termine el partido:_\n"
        f"`/resultado {pick_id} win` o `/resultado {pick_id} loss`"
    )
    await status_msg.edit_text(report, parse_mode="Markdown")


# ──────────────────────────────────────────────
# /resultado <pick_id> <win|loss> — Liquidar un pick
# ──────────────────────────────────────────────

@admin_only
async def cmd_resultado(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Uso: /resultado <pick_id> <win|loss>

    Registra el resultado de un pick, actualiza la banca de cada suscriptor
    y les notifica su nueva situación financiera.
    """
    if len(context.args) != 2:
        await update.message.reply_text(
            "⚠️ *Uso:* `/resultado <pick_id> <win|loss>`\n\n"
            "Ejemplo: `/resultado 42 win`",
            parse_mode="Markdown",
        )
        return

    try:
        pick_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ El pick_id debe ser un número entero.")
        return

    result = context.args[1].lower().strip()
    if result not in ("win", "loss"):
        await update.message.reply_text("❌ El resultado debe ser `win` o `loss`.", parse_mode="Markdown")
        return

    pick = await database.get_pick(pick_id)
    if pick is None:
        await update.message.reply_text(f"❌ No encontré el Pick #{pick_id}.")
        return

    if pick["result"] is not None:
        await update.message.reply_text(
            f"⚠️ El Pick #{pick_id} ya tiene resultado registrado: *{pick['result'].upper()}*.",
            parse_mode="Markdown",
        )
        return

    # Registrar resultado en la BD
    await database.set_pick_result(pick_id, result)

    # Obtener usuarios que recibieron este pick
    user_bets = await database.get_users_for_pick_settlement(pick_id)

    if not user_bets:
        await update.message.reply_text(
            f"ℹ️ Pick #{pick_id} marcado como *{result.upper()}* pero no hay usuarios con banca para actualizar.",
            parse_mode="Markdown",
        )
        return

    status_msg = await update.message.reply_text(
        f"⚙️ Liquidando Pick #{pick_id} ({result.upper()}) para *{len(user_bets)}* usuarios...",
        parse_mode="Markdown",
    )

    updated = failed = blocked = 0

    for bet in user_bets:
        user_id = bet["user_id"]
        chosen_risk = bet.get("chosen_risk", "medio")
        amount_map = {
            "bajo":  bet["low_risk_amount"],
            "medio": bet["mid_risk_amount"],
            "alto":  bet["high_risk_amount"],
        }
        bet_amount = amount_map.get(chosen_risk, bet["mid_risk_amount"])

        if bet_amount <= 0:
            continue

        # Calcular delta de banca
        if result == "win":
            delta = round(bet_amount * (pick["odds"] - 1), 2)
        else:
            delta = -round(bet_amount, 2)

        new_bankroll = await database.update_bankroll(user_id, delta)

        u_data = await database.get_user(user_id)
        u_lang = u_data["language"] if u_data else "en"
        u_sym = u_data["currency_symbol"] if u_data else "$"

        msg = format_result_summary(
            pick_description=pick["description"],
            result=result,
            odds=pick["odds"],
            risk_level=chosen_risk,
            bet_amount=bet_amount,
            new_bankroll=new_bankroll,
            bankroll_change=delta,
            currency=u_sym,
            lang=u_lang,
        )

        try:
            await context.bot.send_message(chat_id=user_id, text=msg, parse_mode="Markdown")
            updated += 1
        except Forbidden:
            blocked += 1
            logger.warning(f"Usuario {user_id} bloqueó el bot (resultado).")
        except TelegramError as e:
            failed += 1
            logger.error(f"Error notificando resultado a user_id={user_id}: {e}")

        await asyncio.sleep(0.05)

    result_emoji = "🎉" if result == "win" else "😔"
    report = (
        f"{result_emoji} *Pick #{pick_id} liquidado: {result.upper()}*\n\n"
        f"📋 {pick['description']}\n"
        f"📊 Cuota: *{pick['odds']:.2f}*\n\n"
        f"👥 Usuarios notificados: *{updated}*\n"
        f"🚫 Bloqueados: *{blocked}*\n"
        f"❌ Errores: *{failed}*"
    )
    await status_msg.edit_text(report, parse_mode="Markdown")


# ──────────────────────────────────────────────
# /enviar_pick <mensaje> — Mensaje libre (análisis, noticias)
# ──────────────────────────────────────────────

@admin_only
async def cmd_enviar_pick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Envía un mensaje de texto libre a todos los suscriptores.
    Ideal para análisis previos, noticias o comunicados sin pick estructurado.
    """
    if not context.args:
        await update.message.reply_text(
            "⚠️ *Uso:* `/enviar_pick <mensaje>`\n\n"
            "Para picks con cálculo de banca usa `/nuevo_pick`.",
            parse_mode="Markdown",
        )
        return

    pick_message = " ".join(context.args)
    paid_users = await database.get_all_users()

    if not paid_users:
        await update.message.reply_text("ℹ️ No hay usuarios registrados.")
        return

    total = len(paid_users)
    sent = failed = blocked = 0

    status_msg = await update.message.reply_text(
        f"📤 Enviando mensaje a *{total}* usuarios...",
        parse_mode="Markdown",
    )

    formatted = (
        f"📢 *Mensaje — Picks Deportivos*\n"
        f"{'━' * 24}\n\n"
        f"{pick_message}\n\n"
        f"{'━' * 24}\n"
        f"_Exclusivo para la comunidad de Picks Deportivos_"
    )

    for user_id in paid_users:
        try:
            await context.bot.send_message(chat_id=user_id, text=formatted, parse_mode="Markdown")
            sent += 1
        except Forbidden:
            blocked += 1
        except TelegramError as e:
            failed += 1
            logger.error(f"Error enviando a user_id={user_id}: {e}")
        except Exception as e:
            failed += 1
            logger.error(f"Error inesperado user_id={user_id}: {e}")
        await asyncio.sleep(0.05)

    await status_msg.edit_text(
        f"✅ *Envío completado*\n\n"
        f"👥 Total: *{total}* | ✔️ Enviados: *{sent}* | 🚫 Bloqueados: *{blocked}* | ❌ Errores: *{failed}*",
        parse_mode="Markdown",
    )


# ──────────────────────────────────────────────
# /stats — Estadísticas generales
# ──────────────────────────────────────────────

@admin_only
async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Muestra estadísticas generales de usuarios y picks."""
    stats = await database.get_stats()
    picks = await database.get_recent_picks(5)

    picks_text = ""
    if picks:
        picks_text = "\n\n📌 *Últimos picks:*\n"
        for p in picks:
            result_icon = {"win": "✅", "loss": "❌", None: "⏳"}.get(p["result"], "❓")
            picks_text += f"  #{p['id']} {result_icon} {p['description'][:30]}... @{p['odds']:.2f}\n"

    text = (
        f"📊 *Estadísticas del Bot*\n\n"
        f"👤 Total usuarios: *{stats['total_users']}*\n"
        f"💎 Suscriptores activos: *{stats['paid_users']}*\n"
        f"🏦 Con banca configurada: *{stats['with_bankroll']}*\n"
        f"💰 Banca promedio: *{CURRENCY}{stats['avg_bankroll']:,.2f}*"
        f"{picks_text}"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


# ──────────────────────────────────────────────
# /activar_manual <user_id>
# ──────────────────────────────────────────────

@admin_only
async def cmd_activar_manual(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Activa manualmente la suscripción de un usuario."""
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text(
            "⚠️ *Uso:* `/activar_manual <user_id>`", parse_mode="Markdown"
        )
        return

    target_id = int(context.args[0])
    user_data = await database.get_user(target_id)

    if user_data is None:
        await update.message.reply_text(f"❌ Usuario `{target_id}` no encontrado en la BD.")
        return

    await database.set_user_paid(target_id)
    await update.message.reply_text(
        f"✅ Suscripción activada para `{target_id}` (@{user_data.get('username', 'N/A')}).",
        parse_mode="Markdown",
    )


# ──────────────────────────────────────────────
# /picks_recientes — Ver últimos picks publicados
# ──────────────────────────────────────────────

@admin_only
async def cmd_picks_recientes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Lista los últimos 10 picks con su resultado."""
    picks = await database.get_recent_picks(10)

    if not picks:
        await update.message.reply_text("ℹ️ No hay picks publicados aún.")
        return

    lines = ["📋 *Últimos picks publicados:*\n"]
    for p in picks:
        result_icon = {"win": "✅ WIN", "loss": "❌ LOSS", None: "⏳ Pendiente"}.get(p["result"], "❓")
        lines.append(
            f"*#{p['id']}* | {result_icon}\n"
            f"  📋 {p['description'][:40]}\n"
            f"  📊 @{p['odds']:.2f} | Conf: {p['confidence']:.0f}%\n"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


# Removed handle_group_mention as channels don't support bot mentions in the same way
