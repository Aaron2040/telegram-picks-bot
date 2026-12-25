# handlers/payment_handlers.py
# Lógica de facturación y pagos con Telegram Stars

import logging

from telegram import Update, InlineKeyboardMarkup
from utils.buttons import inline_button
from telegram.ext import ContextTypes

import database
from config import LIVEPICKS_CHANNEL_ID
from utils.i18n import get_string

logger = logging.getLogger(__name__)


async def handle_pre_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Telegram envía este evento antes de completar el cobro.
    Debemos responder con answer_pre_checkout_query(ok=True) para aprobar el pago,
    o con ok=False y un mensaje de error para rechazarlo.
    """
    query = update.pre_checkout_query

    if query is None:
        return

    try:
        await query.answer(ok=True)
        logger.info(
            f"✅ pre_checkout_query aprobado → user_id={query.from_user.id}, "
            f"payload={query.invoice_payload}"
        )
    except Exception as e:
        logger.error(f"Error al responder pre_checkout_query: {e}")
        try:
            await query.answer(ok=False, error_message="Error interno. Por favor intenta de nuevo.")
        except Exception:
            pass


async def handle_successful_payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Telegram envía este evento cuando el pago se ha completado con éxito.
    1. Marca al usuario como suscriptor en la BD.
    2. Intenta agregarlo directamente al grupo LivePicks (bot debe ser admin con permiso de invitar).
    3. Si no se puede agregar directamente, genera un invite link de un solo uso.
    4. Notifica al usuario en su idioma con el acceso al grupo.
    """
    user = update.effective_user
    payment = update.message.successful_payment if update.message else None

    if user is None or payment is None:
        return

    user_id = user.id

    try:
        # Marcar al usuario como suscriptor en la BD
        await database.set_user_paid(user_id)

        # Recuperar datos del usuario para el idioma
        user_data = await database.get_user(user_id)
        lang = user_data["language"] if user_data else "es"

        # ── Intentar agregar directamente al grupo ───────────────────────
        invite_link_url = None
        added_directly = False

        if LIVEPICKS_CHANNEL_ID != 0:
            try:
                await context.bot.add_chat_member(
                    chat_id=LIVEPICKS_CHANNEL_ID,
                    user_id=user_id,
                )
                added_directly = True
                await database.set_user_livepicks_joined(user_id)
                logger.info(f"✅ Usuario {user_id} agregado directamente al grupo LivePicks.")
            except Exception as e:
                logger.info(f"ℹ️ No se pudo agregar directamente ({e}), generando invite link...")
                # Fallback: generar invite link de un solo uso
                try:
                    link_obj = await context.bot.create_chat_invite_link(
                        chat_id=LIVEPICKS_CHANNEL_ID,
                        member_limit=1,
                        name=f"Premium-{user_id}"
                    )
                    invite_link_url = link_obj.invite_link
                except Exception as e2:
                    logger.error(f"❌ No se pudo generar invite link: {e2}")

        # ── Construir respuesta según resultado ──────────────────────────
        welcome_text = get_string(lang, "welcome_livepicks_paid")

        if added_directly:
            # Ya fue agregado automáticamente
            confirm_msgs = {
                "en": (
                    f"🎉 *Payment successful! You now have access to LivePicks VIP!*\n\n"
                    f"✅ You have been automatically added to the exclusive group.\n"
                    f"📊 Every live pick comes with a personalized Kelly button.\n\n"
                    f"_Open the LivePicks group in your chats list to see the picks._"
                ),
                "es": (
                    f"🎉 *¡Pago exitoso! ¡Ya tienes acceso a LivePicks VIP!*\n\n"
                    f"✅ Has sido agregado automáticamente al grupo exclusivo.\n"
                    f"📊 Cada pick live incluye un botón Kelly personalizado para tu banca.\n\n"
                    f"_Abre el grupo LivePicks en tu lista de chats para ver los picks._"
                ),
                "pt": (
                    f"🎉 *Pagamento bem-sucedido! Você já tem acesso ao LivePicks VIP!*\n\n"
                    f"✅ Você foi adicionado automaticamente ao grupo exclusivo.\n"
                    f"📊 Cada pick ao vivo inclui um botão Kelly personalizado.\n\n"
                    f"_Abra o grupo LivePicks na lista de chats._"
                ),
                "fr": (
                    f"🎉 *Paiement réussi ! Vous avez maintenant accès à LivePicks VIP !*\n\n"
                    f"✅ Vous avez été ajouté automatiquement au groupe exclusif.\n"
                    f"📊 Chaque pick en direct inclut un bouton Kelly personnalisé.\n\n"
                    f"_Ouvrez le groupe LivePicks dans votre liste de chats._"
                ),
                "de": (
                    f"🎉 *Zahlung erfolgreich! Sie haben jetzt Zugang zu LivePicks VIP!*\n\n"
                    f"✅ Sie wurden automatisch zur exklusiven Gruppe hinzugefügt.\n"
                    f"📊 Jeder Live-Tipp enthält einen personalisierten Kelly-Button.\n\n"
                    f"_Öffnen Sie die LivePicks-Gruppe in Ihrer Chat-Liste._"
                ),
            }
            await update.message.reply_text(
                confirm_msgs.get(lang, confirm_msgs["es"]),
                parse_mode="Markdown",
            )
        elif invite_link_url:
            # Enviar enlace de un solo uso
            keyboard = InlineKeyboardMarkup([
                [inline_button(get_string(lang, "join_livepicks_btn"), url=invite_link_url)]
            ])
            await update.message.reply_text(
                welcome_text,
                parse_mode="Markdown",
                reply_markup=keyboard
            )
        else:
            # Error generando acceso
            await update.message.reply_text(
                "⚠️ Pago recibido pero ocurrió un error generando tu acceso al grupo. "
                "Por favor contacta al administrador con tu comprobante de pago."
            )

        logger.info(
            f"💰 Pago exitoso → user_id={user_id} (@{user.username}), "
            f"stars={payment.total_amount}, charge_id={payment.telegram_payment_charge_id}, "
            f"added_directly={added_directly}"
        )

    except Exception as e:
        logger.error(f"Error procesando pago exitoso para user_id={user_id}: {e}")
        await update.message.reply_text(
            "⚠️ Pago recibido pero ocurrió un error activando tu cuenta o generando el enlace al canal VIP. "
            "Por favor contacta al administrador con tu comprobante de pago."
        )
