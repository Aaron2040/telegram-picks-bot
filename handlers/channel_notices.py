"""Private admin drafts for LuckyGuy. Only a current, confirmed preview can be sent."""
import logging
import re
import secrets
from dataclasses import dataclass
from decimal import Decimal
from html import escape
from pathlib import Path

from telegram import InlineKeyboardMarkup
from telegram.error import TelegramError
from telegram.ext import (ApplicationHandlerStop, CallbackQueryHandler, CommandHandler,
                          MessageHandler, filters)

from config import ADMIN_CHAT_ID, GENERAL_CHANNEL_ID
from handlers import trials
from utils.buttons import inline_button

log = logging.getLogger(__name__)
SAMPLE = Path(__file__).resolve().parents[1] / "assets" / "lucky" / "aviso-ejemplo.png"
PHASE = {"pre": "⚽ PREPARTIDO", "live": "🔴 EN VIVO"}
EXAMPLE = ("Atlético de Madrid vs. FC Barcelona\nLaLiga · 15:00 (Lima)\n"
           "Más de 2,5 goles\n1,85")
GUIDE = ("Escribe un dato por línea\n"
         "1. Partido\n2. Competición y hora o marcador\n3. Pronóstico\n4. Cuota decimal\n"
         "Puedes añadir una quinta línea con una nota.\n\n"
         "Ejemplo ficticio\n" + EXAMPLE)
KEY = "lucky_channel_notice"


@dataclass
class Draft:
    step: str = "phase"
    phase: str = ""
    photo: str = ""
    raw: str = ""
    caption: str = ""
    token: str = ""
    message_id: int = 0


def caption_for(phase, raw, *, demo=False):
    lines = [line.strip() for line in raw.strip().splitlines()]
    if len(lines) not in (4, 5) or not all(lines):
        raise ValueError("Faltan datos o hay líneas vacías.")
    match, event, prediction, price, *note = lines
    if not re.fullmatch(r"[0-9]{1,6}(?:[.,][0-9]{1,3})?", price) or Decimal(price.replace(",", ".")) <= 1:
        raise ValueError("La cuota debe ser un número mayor que 1, por ejemplo 1,85.")
    body = ("<b>SIMULACIÓN · DATOS FICTICIOS</b>\n\n" if demo else "")
    body += (f"<b>{PHASE[phase]} · LuckyGuy</b>\n"
             f"<b>{escape(match)}</b>\n{escape(event)}\n\n"
             f"Pronóstico · <b>{escape(prediction)}</b>\n"
             f"Cuota de referencia · <b>{price.replace('.', ',')}</b>")
    if note:
        body += "\n\n" + escape(note[0])
    body += "\n\n<i>Solo mayores de edad · Juega con responsabilidad.</i>"
    if len(body.encode("utf-16-le")) // 2 > 1024:
        raise ValueError("El aviso es demasiado largo. Acorta el texto.")
    return body


def authorized(update):
    user, chat = update.effective_user, update.effective_chat
    return bool(user and chat and chat.type == "private" and not user.is_bot
                and chat.id == user.id == ADMIN_CHAT_ID)


def keyboard(draft):
    draft.token = secrets.token_hex(8)
    def button(text, action, style="primary"):
        return inline_button(text, callback_data=f"notice:{draft.token}:{action}", style=style)
    rows = []
    if draft.step == "phase":
        rows.append([button("Prepartido", "pre"), button("En vivo", "live")])
    elif draft.step == "preview":
        rows.append([button("Publicar en LuckyGuy", "post", "success")])
        rows.append([button("Editar datos", "edit"), button("Cambiar imagen", "photo")])
    rows.append([button("Cancelar", "cancel", "danger")])
    return InlineKeyboardMarkup(rows)


async def prompt(bot, draft, text):
    sent = await bot.send_message(chat_id=ADMIN_CHAT_ID, text=text, reply_markup=keyboard(draft))
    draft.message_id = sent.message_id


async def preview(bot, draft):
    draft.step = "preview"
    sent = await bot.send_photo(chat_id=ADMIN_CHAT_ID, photo=draft.photo, caption=draft.caption,
                                parse_mode="HTML", reply_markup=keyboard(draft))
    draft.message_id = sent.message_id


async def simulate(update, ctx):
    if not authorized(update):
        return
    # This example never creates a publishable draft.
    with SAMPLE.open("rb") as picture:
        await ctx.bot.send_photo(chat_id=ADMIN_CHAT_ID, photo=picture,
                                 caption=caption_for("pre", EXAMPLE, demo=True), parse_mode="HTML")
    await update.message.reply_text("Simulación privada. Para preparar un aviso real, escribe /aviso.")


async def start(update, ctx):
    if not authorized(update):
        return
    draft = Draft()
    ctx.user_data[KEY] = draft
    await prompt(ctx.bot, draft, "Nuevo aviso para LuckyGuy\n\nElige el tipo de partido. "
                 "Solo se enviará al canal cuando pulses «Publicar en LuckyGuy».")


async def cancel(update, ctx):
    if authorized(update):
        existed = ctx.user_data.pop(KEY, None)
        await update.message.reply_text("Borrador cancelado." if existed else "No hay un aviso pendiente.")


async def receive(update, ctx):
    draft = ctx.user_data.get(KEY)
    if not draft or not authorized(update) or draft.step not in ("image", "data", "replace"):
        return
    msg = update.message
    body = (msg.caption if msg.photo else msg.text) or ""
    if msg.photo:
        draft.photo = msg.photo[-1].file_id
        if draft.step == "replace" and not body:
            await preview(ctx.bot, draft)
            raise ApplicationHandlerStop
    if not draft.photo:
        await prompt(ctx.bot, draft, "Envía la imagen del partido como foto de Telegram.")
    else:
        draft.step = "data"
        if not body:
            await prompt(ctx.bot, draft, GUIDE)
        else:
            try:
                draft.caption = caption_for(draft.phase, body)
            except ValueError as error:
                await prompt(ctx.bot, draft, f"{error}\n\n{GUIDE}")
            else:
                draft.raw = body.strip()
                await preview(ctx.bot, draft)
    # Do not treat an admin's draft as a bankroll or cashout response.
    raise ApplicationHandlerStop


async def valid_destination(bot):
    if not GENERAL_CHANNEL_ID or GENERAL_CHANNEL_ID in trials.CHATS:
        return False
    channel = await bot.get_chat(GENERAL_CHANNEL_ID)
    if (channel.id != GENERAL_CHANNEL_ID or channel.type != "channel"
            or "".join((channel.title or "").split()).casefold() != "luckyguy"):
        return False
    me = await bot.get_chat_member(channel.id, bot.id)
    return me.status == "administrator" and me.can_post_messages is True


async def publish(ctx, draft, query):
    try:
        ready = await valid_destination(ctx.bot)
    except TelegramError:
        ready = False
    if not ready:
        await ctx.bot.send_message(chat_id=ADMIN_CHAT_ID,
            text="No se pudo verificar el canal LuckyGuy o el permiso para publicar. El borrador sigue disponible.")
        return
    # Consume the preview before dispatch. An uncertain send must never be retried automatically.
    if ctx.user_data.get(KEY) is not draft or draft.step != "preview":
        return
    ctx.user_data.pop(KEY)
    try:
        sent = await ctx.bot.send_photo(chat_id=GENERAL_CHANNEL_ID, photo=draft.photo,
                                        caption=draft.caption, parse_mode="HTML")
    except TelegramError:
        await ctx.bot.send_message(chat_id=ADMIN_CHAT_ID,
            text="No pude confirmar la entrega. Revisa LuckyGuy antes de crear otro aviso para evitar duplicados.")
        return
    try:
        await query.edit_message_reply_markup(reply_markup=None)
    except TelegramError:
        log.info("No se pudo retirar el teclado de un aviso ya publicado.")
    link = sent.link
    await ctx.bot.send_message(chat_id=ADMIN_CHAT_ID, text="Publicado en LuckyGuy." + ("\n"+link if link else ""),
                               disable_web_page_preview=True)


async def callback(update, ctx):
    q = update.callback_query
    draft = ctx.user_data.get(KEY)
    _, token, action = q.data.split(":", 2)
    if (not authorized(update) or not draft or token != draft.token
            or not q.message or q.message.message_id != draft.message_id):
        await q.answer("Este borrador ya no está activo.")
        return
    await q.answer()
    if action == "cancel":
        ctx.user_data.pop(KEY, None)
        await q.edit_message_reply_markup(reply_markup=None)
        await ctx.bot.send_message(chat_id=ADMIN_CHAT_ID, text="Borrador cancelado.")
    elif draft.step == "phase" and action in PHASE:
        draft.step, draft.phase = "image", action
        await prompt(ctx.bot, draft, PHASE[action] + "\n\nEnvía la imagen como foto. "
                     "Puedes incluir los datos en el pie de foto o enviarlos después.\n\n" + GUIDE)
    elif draft.step == "preview":
        if action == "post":
            await publish(ctx, draft, q)
        elif action in ("edit", "photo"):
            draft.step = "data" if action == "edit" else "replace"
            await prompt(ctx.bot, draft, ("Envía los datos corregidos en el mismo orden.\n\n" +
                         draft.raw) if action == "edit" else
                         "Envía una nueva foto sin texto para conservar los datos del partido.")


def register(app):
    private = filters.ChatType.PRIVATE & filters.User(ADMIN_CHAT_ID)
    for name, handler in (("aviso", start), ("simular", simulate), ("cancelar_aviso", cancel)):
        app.add_handler(CommandHandler(name, handler, filters=private))
    app.add_handler(CallbackQueryHandler(callback, pattern=r"^notice:[a-f0-9]{16}:[a-z]+$"))
    app.add_handler(MessageHandler(private & (filters.PHOTO | (filters.TEXT & ~filters.COMMAND)), receive), group=-1)
