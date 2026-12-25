# handlers/live_handlers.py
# Módulo de picks en vivo — acceso con pago en Stars ⭐

import asyncio
import io
import logging

from telegram import Update, InlineKeyboardMarkup, LabeledPrice, InputFile
from utils.buttons import inline_button
from telegram.error import Forbidden, TelegramError
from telegram.ext import ContextTypes

import database
from config import (
    ADMIN_CHAT_ID,
    SUBSCRIPTION_PRICE_STARS,
    PRODUCT_TITLE,
    PRODUCT_DESCRIPTION,
    PRODUCT_DESCRIPTION,
    LIVEPICKS_CHANNEL_ID,
)
from utils.i18n import get_string

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Helper: post al canal LivePicks
# ──────────────────────────────────────────────

async def _post_to_livepicks_channel(
    bot, 
    text: str, 
    photo_file_id: str | None = None
) -> None:
    """Publica un pick en vivo en el canal LivePicks."""
    if LIVEPICKS_CHANNEL_ID == 0:
        return
    try:
        if photo_file_id:
            await bot.send_photo(
                chat_id=LIVEPICKS_CHANNEL_ID,
                photo=photo_file_id,
                caption=text,
                parse_mode="Markdown",
            )
        else:
            await bot.send_message(
                chat_id=LIVEPICKS_CHANNEL_ID,
                text=text,
                parse_mode="Markdown",
            )
    except TelegramError as e:
        logger.warning(f"No se pudo publicar en canal LivePicks: {e}")


# ──────────────────────────────────────────────
# Helper: detectar si el primer argumento es una ruta de imagen
# ──────────────────────────────────────────────

SUPPORTED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

def _parse_live_args(args: list[str]) -> tuple[str | None, str]:
    """
    Analiza los argumentos de /enviar_live.
    Si el primer argumento parece una ruta de imagen válida, la separa del texto.

    Retorna: (ruta_imagen_o_None, texto_del_pick)
    """
    import os
    if not args:
        return None, ""

    full_text = " ".join(args)
    lower_text = full_text.lower()
    
    for ext in SUPPORTED_IMAGE_EXTS:
        idx = lower_text.find(ext)
        if idx != -1:
            # Possible path
            path_end = idx + len(ext)
            possible_path = full_text[:path_end].strip()
            
            # Verificamos si realmente existe el archivo con espacios
            if os.path.isfile(possible_path):
                pick_text = full_text[path_end:].strip()
                return possible_path, pick_text

    # Fallback: asumimos que no hay imagen o no existe
    return None, full_text


def _archive_image(image_path: str) -> None:
    """
    Mueve la imagen usada a picks/live/enviados/ con timestamp
    para evitar reenvíos accidentales.
    """
    import os
    import shutil
    from datetime import datetime

    if not os.path.isfile(image_path):
        return

    archive_dir = os.path.join("picks", "live", "enviados")
    os.makedirs(archive_dir, exist_ok=True)

    filename = os.path.basename(image_path)
    name, ext = os.path.splitext(filename)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(archive_dir, f"{name}_{timestamp}{ext}")

    try:
        shutil.move(image_path, dest)
        logger.info(f"🗂️ Imagen archivada: {image_path} → {dest}")
    except Exception as e:
        logger.warning(f"No se pudo archivar la imagen: {e}")


# ──────────────────────────────────────────────
# /live — Estado de suscripción + botón de pago
# ──────────────────────────────────────────────

async def cmd_live(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Muestra el estado actual de la suscripción Live del usuario.
    Si no tiene suscripción activa, ofrece el botón de pago con Telegram Stars.
    """
    user = update.effective_user
    if user is None:
        return

    user_data = await database.get_user(user.id)
    if user_data is None:
        await database.register_user(user.id, user.username)
        user_data = await database.get_user(user.id)

    lang = user_data["language"] if user_data else "en"
    has_paid = user_data["has_paid"] if user_data else False

    if has_paid:
        # Usuario premium — mostrar estado activo
        text = get_string(lang, "live_status_active", stars=SUBSCRIPTION_PRICE_STARS)
        keyboard = InlineKeyboardMarkup([
            [inline_button(get_string(lang, "menu_back"), callback_data="menu_principal")]
        ])
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=keyboard)
    else:
        # Usuario sin suscripción — mostrar info + botón de pago
        text = get_string(lang, "live_status_inactive", stars=SUBSCRIPTION_PRICE_STARS)
        keyboard = InlineKeyboardMarkup([
            [inline_button(
                get_string(lang, "live_subscribe_btn", stars=SUBSCRIPTION_PRICE_STARS),
                callback_data="live_pay"
            )],
            [inline_button(get_string(lang, "menu_back"), callback_data="menu_principal")],
        ])
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=keyboard)


# ──────────────────────────────────────────────
# Callback: botón de pago desde /live o menú
# ──────────────────────────────────────────────

async def callback_live_pay(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Envía la factura de pago con Telegram Stars."""
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "en"

    # Verificar si ya tiene suscripción (edge case: doble click)
    if user_data and user_data["has_paid"]:
        await query.edit_message_text(
            get_string(lang, "live_already_subscribed"),
            parse_mode="Markdown",
        )
        return

    await context.bot.send_invoice(
        chat_id=user.id,
        title=PRODUCT_TITLE,
        description=PRODUCT_DESCRIPTION,
        payload="live_picks_subscription",
        currency="XTR",  # Telegram Stars
        prices=[LabeledPrice(label=PRODUCT_TITLE, amount=SUBSCRIPTION_PRICE_STARS)],
    )


# ──────────────────────────────────────────────
# Callback menu_live (desde menú principal)
# ──────────────────────────────────────────────

async def callback_menu_live(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Entry point desde el botón Live del menú principal."""
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    if user_data is None:
        return

    lang = user_data["language"]
    has_paid = user_data["has_paid"]

    if has_paid:
        text = get_string(lang, "live_status_active", stars=SUBSCRIPTION_PRICE_STARS)
        keyboard = InlineKeyboardMarkup([
            [inline_button(get_string(lang, "menu_back"), callback_data="menu_principal")]
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)
    else:
        text = get_string(lang, "live_status_inactive", stars=SUBSCRIPTION_PRICE_STARS)
        keyboard = InlineKeyboardMarkup([
            [inline_button(
                get_string(lang, "live_subscribe_btn", stars=SUBSCRIPTION_PRICE_STARS),
                callback_data="live_pay"
            )],
            [inline_button(get_string(lang, "menu_back"), callback_data="menu_principal")],
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)


# ──────────────────────────────────────────────
# Admin: /enviar_live — Pick live a todos los suscriptores
# ──────────────────────────────────────────────

async def _translate_pick(text: str, target_lang: str) -> str:
    """
    Traduce el texto del pick al idioma destino usando utils.i18n.translate_text.
    """
    from utils.i18n import translate_text
    return await translate_text(text, target_lang)


def _build_live_keyboard(
    pick_id: int,
) -> InlineKeyboardMarkup:
    """
    Construye el teclado inline para el mensaje de pick live en el grupo LivePicks.
    Los botones son universales: cada usuario recibe su propia respuesta personalizada
    cuando los presiona (popup individual con su Kelly/casas).
    """
    rows = [
        [
            inline_button("📊 Mi Kelly", callback_data=f"live_kelly_{pick_id}"),
            inline_button("✅ Aposté", callback_data=f"live_placed_{pick_id}"),
        ],
        [
            inline_button("💰 Cashout", callback_data=f"live_cashout_{pick_id}"),
            inline_button("❌ Pasé", callback_data=f"live_cancel_{pick_id}"),
        ],
        [
            inline_button("🏦 Mi casa de apuestas", callback_data=f"live_bookmakers_{pick_id}"),
        ],
    ]
    return InlineKeyboardMarkup(rows)


async def cmd_enviar_live(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Publica un pick live URGENTE en el Grupo LivePicks VIP.
    Solo ejecutable por el admin.

    El pick se publica como UN SOLO mensaje en el grupo, con botones interactivos:
    - 📊 Mi Kelly  → popup personalizado con Kelly para la banca del usuario que presiona
    - ✅ Aposté    → registra la apuesta en historial del usuario
    - 💰 Cashout   → gestión de cashout
    - ❌ Pasé      → registra que el usuario no apostó
    - 🏦 Mi casa   → popup con casas del país del usuario

    1000 usuarios pueden interactuar simultáneamente con los botones.

    Uso con imagen:
        /enviar_live picks/live/atletico vs barcelona.png ⚽ Texto del pick

    Uso sin imagen (solo texto):
        /enviar_live ⚽ Texto del pick

    Formato completo con cuota y confianza:
        /enviar_live descripción | cuota | confianza
    """
    import os

    user = update.effective_user
    if user is None or user.id != ADMIN_CHAT_ID:
        if update.message:
            await update.message.reply_text("🚫 No tienes permiso para ejecutar este comando.")
        return

    if not context.args:
        await update.message.reply_text(
            "⚠️ *Uso con imagen:*\n"
            "`/enviar_live picks/live/imagen.jpg ⚽ Texto del pick`\n\n"
            "⚠️ *Uso sin imagen (solo texto):*\n"
            "`/enviar_live descripción | cuota | confianza`\n\n"
            "Ejemplo:\n"
            "`/enviar_live ⚽ Real Madrid - Gana | 1.85 | 65`",
            parse_mode="Markdown",
        )
        return

    # ── Parsear argumentos ──────────────────────────────────────────────
    raw = " ".join(context.args)

    # Verificar si hay imagen
    image_path, pick_raw = _parse_live_args(context.args)
    image_exists = image_path and os.path.isfile(image_path)

    if not image_exists and image_path:
        logger.warning(f"⚠️ Imagen no encontrada: {image_path} — se enviará solo texto.")
        await update.message.reply_text(
            f"⚠️ Imagen no encontrada: `{image_path}`\nSe publicará solo con texto.",
            parse_mode="Markdown",
        )

    # Parsear cuota y confianza si vienen en el texto (formato: desc | cuota | conf)
    odds = 1.0
    confidence = 70.0
    pick_text = pick_raw.strip()
    if "|" in pick_raw:
        parts = [p.strip() for p in pick_raw.split("|")]
        if len(parts) >= 3:
            try:
                odds = float(parts[1].replace(",", "."))
                confidence = float(parts[2].replace(",", "."))
                pick_text = parts[0].strip()
            except ValueError:
                pass  # Usar valores default
        elif len(parts) == 1:
            pick_text = parts[0].strip()

    if not pick_text:
        await update.message.reply_text(
            "⚠️ Debes incluir el texto del pick.",
            parse_mode="Markdown",
        )
        return

    status_msg = await update.message.reply_text(
        "📡 Preparando pick live para el grupo LivePicks...",
        parse_mode="Markdown",
    )

    # ── Registrar el pick en la BD ──────────────────────────────────────
    pick_id = await database.save_pick(
        description=pick_text,
        odds=odds,
        confidence=confidence,
    )
    logger.info(f"📌 Pick live registrado en BD con id={pick_id}")

    # ── Subir imagen UNA VEZ para obtener file_id reutilizable ──────────
    photo_file_id: str | None = None
    if image_exists:
        fname = os.path.basename(image_path)
        try:
            with open(image_path, "rb") as f:
                upload_msg = await context.bot.send_photo(
                    chat_id=update.effective_user.id,
                    photo=InputFile(f, filename=fname),
                    caption="⏳ _Preparando..._",
                    parse_mode="Markdown",
                )
            photo_file_id = upload_msg.photo[-1].file_id
            try:
                await upload_msg.delete()
            except Exception:
                pass
            logger.info(f"✅ file_id obtenido para imagen.")
        except Exception as e:
            logger.error(f"❌ Error al subir imagen: {e}. Se publicará sin imagen.")
            photo_file_id = None

    # ── Construir mensaje del pick para el grupo LivePicks ──────────────
    from utils.kelly import suggest_bets as _suggest_bets
    preview = _suggest_bets(1000.0, odds, confidence) if odds > 1.0 else None

    ev_line = ""
    if preview:
        ev_str = f"{'+' if preview.expected_value >= 0 else ''}{preview.expected_value*100:.1f}%"
        ev_line = f"📈 EV: *{ev_str}* | Conf: *{confidence:.0f}%*\n"

    group_text = (
        f"⚡ *LIVE PICK #{pick_id} — URGENTE* 🔴\n"
        f"{'━' * 24}\n\n"
        f"📋 {pick_text}\n\n"
        f"📊 Cuota: *{odds:.2f}*\n"
        f"{ev_line}"
        f"{'━' * 24}\n"
        f"👇 _Toca los botones para personalizar tu apuesta_"
    )

    # Botones universales — cada usuario recibe respuesta personalizada al presionar
    live_keyboard = _build_live_keyboard(pick_id)

    # ── Publicar en el grupo LivePicks ──────────────────────────────────
    try:
        if photo_file_id:
            await context.bot.send_photo(
                chat_id=LIVEPICKS_CHANNEL_ID,
                photo=photo_file_id,
                caption=group_text,
                parse_mode="Markdown",
                reply_markup=live_keyboard,
            )
        else:
            await context.bot.send_message(
                chat_id=LIVEPICKS_CHANNEL_ID,
                text=group_text,
                parse_mode="Markdown",
                reply_markup=live_keyboard,
            )
        logger.info(f"✅ Live Pick #{pick_id} publicado en grupo LivePicks.")
    except TelegramError as e:
        logger.error(f"❌ No se pudo publicar en grupo LivePicks: {e}")
        await status_msg.edit_text(
            f"❌ Error publicando en LivePicks: `{e}`\n\n"
            f"Verifica que el bot sea admin del grupo LivePicks.",
            parse_mode="Markdown",
        )
        return

    # ── Archivar imagen si se usó ───────────────────────────────────────
    if image_exists and image_path:
        _archive_image(image_path)

    await status_msg.edit_text(
        f"✅ *Live Pick #{pick_id} publicado en el grupo LivePicks*\n\n"
        f"📋 {pick_text}\n"
        f"📊 @{odds:.2f} | Conf: {confidence:.0f}%\n\n"
        f"🌐 Los miembros del grupo pueden presionar:\n"
        f"   📊 Mi Kelly — sugerencia personal\n"
        f"   ✅ Aposté / ❌ Pasé / 💰 Cashout\n\n"
        f"_Resultado: `/resultado {pick_id} win` o `/resultado {pick_id} loss`_",
        parse_mode="Markdown",
    )


# ──────────────────────────────────────────────
# Callback: usuario presiona "✅ Apostado"
# ──────────────────────────────────────────────

async def callback_live_placed(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Registra en user_bets que el usuario apostó en este pick live.
    Se activa con callback_data='live_placed_<pick_id>'.
    """
    from utils.i18n import get_string as _get_str

    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "es"

    # Extraer pick_id del callback_data
    try:
        pick_id = int(query.data.replace("live_placed_", ""))
    except ValueError:
        await query.answer("❌ Error interno.", show_alert=True)
        return

    # Comprobar si ya registró esta apuesta
    async with database.get_db() as db:
        async with db.execute(
            "SELECT id FROM user_bets WHERE user_id = ? AND pick_id = ?",
            (user.id, pick_id),
        ) as cursor:
            existing = await cursor.fetchone()

    if existing:
        await query.answer(
            _get_str(lang, "live_bet_already_registered"),
            show_alert=True,
        )
        return

    # Guardar en user_bets (cantidades 0 porque no se ingresaron cuotas Kelly)
    bankroll = user_data["current_bankroll"] or 0.0
    await database.save_user_bet(
        user_id=user.id,
        pick_id=pick_id,
        low_risk=0.0,
        mid_risk=0.0,
        high_risk=0.0,
        bankroll_at_time=bankroll,
        chosen_risk="medio",
    )
    logger.info(f"✅ Usuario {user.id} registró apuesta en pick_id={pick_id}")

    # Reemplazar el botón "Apostado" por "Anulé" y "Cashout"
    cancel_labels = {
        "en": "↩️ I cancelled my bet",
        "es": "↩️ Anulé la apuesta",
        "pt": "↩️ Cancelei a aposta",
        "fr": "↩️ J'ai annulé mon pari",
        "de": "↩️ Ich habe storniert",
    }
    cashout_labels = {
        "en": "💰 I cashed out",
        "es": "💰 Hice Cashout",
        "pt": "💰 Fiz Cashout",
        "fr": "💰 J'ai fait un cashout",
        "de": "💰 Ich habe cashout gemacht",
    }
    try:
        current_markup = query.message.reply_markup
        new_rows = []
        if current_markup:
            for row in current_markup.inline_keyboard:
                # Quitar el botón "Apostado"
                filtered = [btn for btn in row if not (btn.callback_data or "").startswith("live_placed_")]
                if filtered:
                    new_rows.append(filtered)
        # Añadir nueva fila con Cancel + Cashout
        new_rows.insert(0, [
            inline_button(cancel_labels.get(lang, "↩️ Anulé"), callback_data=f"live_cancel_{pick_id}"),
            inline_button(cashout_labels.get(lang, "💰 Cashout"), callback_data=f"live_cashout_{pick_id}"),
        ])
        new_markup = InlineKeyboardMarkup(new_rows)
        await query.edit_message_reply_markup(reply_markup=new_markup)
    except Exception:
        pass  # Si no se puede editar el markup, no es crítico

    await query.answer(_get_str(lang, "live_bet_registered"), show_alert=True)


# ──────────────────────────────────────────────
# Callback: usuario presiona "❌ Anulé la apuesta"
# ──────────────────────────────────────────────

async def callback_live_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    El usuario anula su apuesta registrada en este pick.
    Elimina el registro de user_bets y restaura los botones al estado original.
    Se activa con callback_data='live_cancel_<pick_id>'.
    """
    from utils.i18n import get_string as _get_str, get_bookmakers_for_country

    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "es"
    country = user_data["country"] if user_data else "OTHER"

    try:
        pick_id = int(query.data.replace("live_cancel_", ""))
    except ValueError:
        await query.answer("❌ Error interno.", show_alert=True)
        return

    # Eliminar el registro de user_bets
    async with database.get_db() as db:
        await db.execute(
            "DELETE FROM user_bets WHERE user_id = ? AND pick_id = ?",
            (user.id, pick_id),
        )
        await db.commit()
    logger.info(f"↩️ Usuario {user.id} anuló apuesta en pick_id={pick_id}")

    # Restaurar el teclado con el botón original de 'Apostado' + casas
    keyboard = _build_live_keyboard(pick_id, lang, country)
    try:
        await query.edit_message_reply_markup(reply_markup=keyboard)
    except Exception:
        pass

    cancel_msgs = {
        "en": "↩️ *Bet cancelled.* It has been removed from your history.",
        "es": "↩️ *Apuesta anulada.* Se eliminó de tu historial.",
        "pt": "↩️ *Aposta cancelada.* Foi removida do seu histórico.",
        "fr": "↩️ *Pari annulé.* Il a été supprimé de votre historique.",
        "de": "↩️ *Wette storniert.* Sie wurde aus deiner Historie entfernt.",
    }
    await query.answer(cancel_msgs.get(lang, cancel_msgs["es"]), show_alert=True)


# ──────────────────────────────────────────────
# Callback: usuario presiona "💰 Hice Cashout"
# ──────────────────────────────────────────────

async def callback_live_cashout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    El usuario hizo cashout en este pick.
    Le pide que ingrese el monto total cobrado para actualizar su banca.
    Se activa con callback_data='live_cashout_<pick_id>'.
    """
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    user_data = await database.get_user(user.id)
    lang = user_data["language"] if user_data else "es"

    try:
        pick_id = int(query.data.replace("live_cashout_", ""))
    except ValueError:
        return

    # Guardar el pick_id en contexto para el siguiente mensaje
    context.user_data["cashout_pick_id"] = pick_id
    context.user_data["cashout_lang"] = lang
    context.user_data["cashout_bankroll"] = user_data.get("current_bankroll") or 0.0

    cashout_prompts = {
        "en": (
            f"💰 *Cashout registered for Pick #{pick_id}*\n\n"
            "Please reply with the *total amount you received* from the cashout.\n"
            "_Example: 45.50_"
        ),
        "es": (
            f"💰 *Cashout registrado para Pick #{pick_id}*\n\n"
            "Por favor responde con el *monto total que cobraste* del cashout.\n"
            "_Ejemplo: 45.50_"
        ),
        "pt": (
            f"💰 *Cashout registrado para Pick #{pick_id}*\n\n"
            "Por favor responda com o *valor total recebido* no cashout.\n"
            "_Exemplo: 45.50_"
        ),
        "fr": (
            f"💰 *Cashout enregistré pour Pick #{pick_id}*\n\n"
            "Veuillez répondre avec le *montant total reçu* du cashout.\n"
            "_Exemple: 45.50_"
        ),
        "de": (
            f"💰 *Cashout für Pick #{pick_id} registriert*\n\n"
            "Bitte antworte mit dem *Gesamtbetrag, den du erhalten hast*.\n"
            "_Beispiel: 45.50_"
        ),
    }
    await query.message.reply_text(
        cashout_prompts.get(lang, cashout_prompts["es"]),
        parse_mode="Markdown",
    )


async def handle_cashout_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Recibe el monto de cashout que escribió el usuario.
    Actualiza su banca con la ganancia parcial y marca la apuesta como liquidada.
    Solo se activa si context.user_data tiene 'cashout_pick_id'.
    """
    if "cashout_pick_id" not in context.user_data:
        return  # No es una respuesta de cashout, ignorar

    pick_id = context.user_data.pop("cashout_pick_id")
    lang = context.user_data.pop("cashout_lang", "es")
    original_bankroll = context.user_data.pop("cashout_bankroll", 0.0)

    text = (update.message.text or "").strip().replace(",", ".")
    try:
        cashout_amount = float(text)
        if cashout_amount <= 0:
            raise ValueError
    except ValueError:
        error_msgs = {
            "en": "⚠️ Please enter a valid positive number. Example: `45.50`",
            "es": "⚠️ Por favor ingresa un número válido y positivo. Ejemplo: `45.50`",
            "pt": "⚠️ Por favor insira um número válido e positivo. Exemplo: `45.50`",
            "fr": "⚠️ Veuillez entrer un nombre valide et positif. Exemple: `45.50`",
            "de": "⚠️ Bitte gib eine gültige positive Zahl ein. Beispiel: `45.50`",
        }
        context.user_data["cashout_pick_id"] = pick_id  # Restaurar para reintentar
        context.user_data["cashout_lang"] = lang
        context.user_data["cashout_bankroll"] = original_bankroll
        await update.message.reply_text(
            error_msgs.get(lang, error_msgs["es"]),
            parse_mode="Markdown",
        )
        return

    user = update.effective_user

    # Obtener la banca actual del usuario y calcular la ganancia neta del cashout
    user_data = await database.get_user(user.id)
    current_bankroll = user_data.get("current_bankroll") or 0.0

    # La ganancia del cashout = monto cobrado - monto apostado (desconocido en live picks sin Kelly)
    # Como no tenemos el monto apostado exacto en live picks, simplemente sumamos lo cobrado a la banca
    new_bankroll = current_bankroll + cashout_amount
    async with database.get_db() as db:
        await db.execute(
            "UPDATE users SET current_bankroll = ? WHERE user_id = ?",
            (new_bankroll, user.id),
        )
        # Marcar el user_bet de este pick como 'cashout' (resultado especial)
        await db.execute(
            "UPDATE user_bets SET chosen_risk = 'cashout' WHERE user_id = ? AND pick_id = ?",
            (user.id, pick_id),
        )
        await db.commit()
    logger.info(f"💰 Cashout user={user.id} pick_id={pick_id} monto={cashout_amount} nueva_banca={new_bankroll}")

    user_data_updated = await database.get_user(user.id)
    currency = user_data_updated.get("currency_symbol") or "$"

    success_msgs = {
        "en": (
            f"✅ *Cashout recorded!*\n\n"
            f"💰 Amount received: *{currency}{cashout_amount:,.2f}*\n"
            f"🏦 New bankroll: *{currency}{new_bankroll:,.2f}*"
        ),
        "es": (
            f"✅ *¡Cashout registrado!*\n\n"
            f"💰 Monto cobrado: *{currency}{cashout_amount:,.2f}*\n"
            f"🏦 Nueva banca: *{currency}{new_bankroll:,.2f}*"
        ),
        "pt": (
            f"✅ *Cashout registrado!*\n\n"
            f"💰 Valor recebido: *{currency}{cashout_amount:,.2f}*\n"
            f"🏦 Nova banca: *{currency}{new_bankroll:,.2f}*"
        ),
        "fr": (
            f"✅ *Cashout enregistré!*\n\n"
            f"💰 Montant reçu: *{currency}{cashout_amount:,.2f}*\n"
            f"🏦 Nouvelle bankroll: *{currency}{new_bankroll:,.2f}*"
        ),
        "de": (
            f"✅ *Cashout erfasst!*\n\n"
            f"💰 Erhaltener Betrag: *{currency}{cashout_amount:,.2f}*\n"
            f"🏦 Neue Bankroll: *{currency}{new_bankroll:,.2f}*"
        ),
    }
    await update.message.reply_text(
        success_msgs.get(lang, success_msgs["es"]),
        parse_mode="Markdown",
    )


# ──────────────────────────────────────────────
# Callback: 📊 Mi Kelly — popup personalizado en grupo LivePicks
# ──────────────────────────────────────────────

async def callback_live_kelly(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Muestra un popup con la sugerencia Kelly personalizada para la banca del usuario.
    Visible SOLO para el usuario que presionó el botón.
    Funciona con 1000+ usuarios simultáneos en el grupo.
    """
    query = update.callback_query

    user = update.effective_user
    if user is None:
        await query.answer()
        return

    user_data = await database.get_user(user.id)
    if not user_data:
        await database.register_user(user.id, user.username)
        await query.answer(
            "⚙️ Primero configura tu perfil en el bot con /start",
            show_alert=True
        )
        return

    lang = user_data.get("language", "es")

    if not user_data.get("bankroll_set") or not user_data.get("current_bankroll"):
        no_bankroll = {
            "en": "⚙️ Set up your bankroll first:\nOpen the bot → /start → Set up Bankroll",
            "es": "⚙️ Configura tu banca primero:\nAbre el bot → /start → Configurar mi Banca",
            "pt": "⚙️ Configure sua banca primeiro:\nAbra o bot → /start → Configurar Banca",
            "fr": "⚙️ Configurez d'abord votre capital:\nOuvrez le bot → /start → Configurer Capital",
            "de": "⚙️ Richten Sie zuerst Ihre Bankroll ein:\nÖffnen Sie den Bot → /start → Bankroll Einrichten",
        }
        await query.answer(no_bankroll.get(lang, no_bankroll["en"]), show_alert=True)
        return

    # Extraer pick_id del callback_data: "live_kelly_{pick_id}"
    try:
        pick_id = int(query.data.replace("live_kelly_", ""))
    except ValueError:
        await query.answer("❌ Error interno.", show_alert=True)
        return

    pick = await database.get_pick(pick_id)
    if not pick:
        await query.answer("⚠️ Pick no encontrado.", show_alert=True)
        return

    bankroll = user_data["current_bankroll"]
    sym = user_data.get("currency_symbol", "$")
    code = user_data.get("currency_code", "USD")

    odds = pick.get("odds", 1.0)
    confidence = pick.get("confidence", 70.0)

    if odds <= 1.0:
        await query.answer("⚠️ Cuota inválida para este pick.", show_alert=True)
        return

    from utils.kelly import suggest_bets as _suggest_bets
    analysis = _suggest_bets(bankroll, odds, confidence)
    s = analysis.suggestions
    ev_str = f"{'+' if analysis.expected_value >= 0 else ''}{analysis.expected_value*100:.1f}%"

    kelly_msgs = {
        "en": (
            f"📊 Kelly — Pick #{pick_id}\n"
            f"💰 Bankroll: {sym}{bankroll:,.2f} {code}\n\n"
            f"🟢 Low:    {sym}{s['bajo'].amount:,.2f} ({s['bajo'].pct_of_bankroll:.1f}%)\n"
            f"🟡 Medium: {sym}{s['medio'].amount:,.2f} ({s['medio'].pct_of_bankroll:.1f}%)\n"
            f"🔴 High:   {sym}{s['alto'].amount:,.2f} ({s['alto'].pct_of_bankroll:.1f}%)\n\n"
            f"📈 EV: {ev_str}"
        ),
        "es": (
            f"📊 Kelly — Pick #{pick_id}\n"
            f"💰 Tu banca: {sym}{bankroll:,.2f} {code}\n\n"
            f"🟢 Bajo:  {sym}{s['bajo'].amount:,.2f} ({s['bajo'].pct_of_bankroll:.1f}%)\n"
            f"🟡 Medio: {sym}{s['medio'].amount:,.2f} ({s['medio'].pct_of_bankroll:.1f}%)\n"
            f"🔴 Alto:  {sym}{s['alto'].amount:,.2f} ({s['alto'].pct_of_bankroll:.1f}%)\n\n"
            f"📈 EV: {ev_str}"
        ),
        "pt": (
            f"📊 Kelly — Pick #{pick_id}\n"
            f"💰 Banca: {sym}{bankroll:,.2f} {code}\n\n"
            f"🟢 Baixo:  {sym}{s['bajo'].amount:,.2f} ({s['bajo'].pct_of_bankroll:.1f}%)\n"
            f"🟡 Médio:  {sym}{s['medio'].amount:,.2f} ({s['medio'].pct_of_bankroll:.1f}%)\n"
            f"🔴 Alto:   {sym}{s['alto'].amount:,.2f} ({s['alto'].pct_of_bankroll:.1f}%)\n\n"
            f"📈 EV: {ev_str}"
        ),
        "fr": (
            f"📊 Kelly — Pick #{pick_id}\n"
            f"💰 Capital: {sym}{bankroll:,.2f} {code}\n\n"
            f"🟢 Faible:  {sym}{s['bajo'].amount:,.2f} ({s['bajo'].pct_of_bankroll:.1f}%)\n"
            f"🟡 Moyen:   {sym}{s['medio'].amount:,.2f} ({s['medio'].pct_of_bankroll:.1f}%)\n"
            f"🔴 Élevé:   {sym}{s['alto'].amount:,.2f} ({s['alto'].pct_of_bankroll:.1f}%)\n\n"
            f"📈 EV: {ev_str}"
        ),
        "de": (
            f"📊 Kelly — Pick #{pick_id}\n"
            f"💰 Bankroll: {sym}{bankroll:,.2f} {code}\n\n"
            f"🟢 Niedrig:  {sym}{s['bajo'].amount:,.2f} ({s['bajo'].pct_of_bankroll:.1f}%)\n"
            f"🟡 Mittel:   {sym}{s['medio'].amount:,.2f} ({s['medio'].pct_of_bankroll:.1f}%)\n"
            f"🔴 Hoch:     {sym}{s['alto'].amount:,.2f} ({s['alto'].pct_of_bankroll:.1f}%)\n\n"
            f"📈 EV: {ev_str}"
        ),
    }

    popup_text = kelly_msgs.get(lang, kelly_msgs["es"])
    await query.answer(popup_text, show_alert=True)


# ──────────────────────────────────────────────
# Callback: 🏦 Mi casa de apuestas — popup en grupo LivePicks
# ──────────────────────────────────────────────

async def callback_live_bookmakers(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Muestra popup con casas de apuestas según el país del usuario que presionó.
    Luego envía un DM con botones de enlaces clicables (los popups no soportan URLs).
    """
    from utils.i18n import get_bookmakers_for_country, COUNTRIES
    query = update.callback_query

    user = update.effective_user
    if user is None:
        await query.answer()
        return

    user_data = await database.get_user(user.id)
    if not user_data:
        await database.register_user(user.id, user.username)
        await query.answer("⚙️ Configura tu perfil en el bot con /start", show_alert=True)
        return

    lang = user_data.get("language", "es")
    country = user_data.get("country", "OTHER")
    country_info = COUNTRIES.get(country, COUNTRIES["OTHER"])
    bookmakers = get_bookmakers_for_country(country)[:4]

    if not bookmakers:
        msgs = {
            "en": f"⚠️ No bookmakers for {country_info['name']}.\nSet your country: /start → Settings",
            "es": f"⚠️ No hay casas para {country_info['name']}.\nConfigura tu país: /start → Ajustes",
            "pt": f"⚠️ Sem casas para {country_info['name']}.\n/start → Configurações",
            "fr": f"⚠️ Aucun bookmaker pour {country_info['name']}.\n/start → Paramètres",
            "de": f"⚠️ Keine Buchmacher für {country_info['name']}.\n/start → Einstellungen",
        }
        await query.answer(msgs.get(lang, msgs["en"]), show_alert=True)
        return

    # Popup de confirmación (sin URLs clicables)
    bm_list = "\n".join([f"🔗 {bm['name']}" for bm in bookmakers])
    header = {
        "en": f"🏦 Bookmakers for {country_info['flag']} {country_info['name']}:",
        "es": f"🏦 Casas para {country_info['flag']} {country_info['name']}:",
        "pt": f"🏦 Casas para {country_info['flag']} {country_info['name']}:",
        "fr": f"🏦 Bookmakers pour {country_info['flag']} {country_info['name']} :",
        "de": f"🏦 Buchmacher für {country_info['flag']} {country_info['name']}:",
    }
    await query.answer(f"{header.get(lang, header['en'])}\n\n{bm_list}", show_alert=True)

    # Enviar DM con botones clicables
    rows = [[inline_button(f"🔗 {bm['name']}", url=bm["url"])] for bm in bookmakers]
    dm_header = {
        "en": f"🏦 *Bookmakers — {country_info['flag']} {country_info['name']}*\n_Tap to open:_",
        "es": f"🏦 *Casas de apuestas — {country_info['flag']} {country_info['name']}*\n_Toca para abrir:_",
        "pt": f"🏦 *Casas — {country_info['flag']} {country_info['name']}*\n_Toque para abrir:_",
        "fr": f"🏦 *Bookmakers — {country_info['flag']} {country_info['name']}*\n_Cliquer pour ouvrir :_",
        "de": f"🏦 *Buchmacher — {country_info['flag']} {country_info['name']}*\n_Klicken zum Öffnen:_",
    }
    try:
        await context.bot.send_message(
            chat_id=user.id,
            text=dm_header.get(lang, dm_header["en"]),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(rows),
        )
    except Exception:
        pass  # Silencioso si no puede hacer DM
