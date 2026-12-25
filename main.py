# main.py
# Punto de entrada del bot de Telegram — Picks Deportivos Premium con Gestión de Banca

import logging
import asyncio
from telegram.ext import ChatJoinRequestHandler
from handlers import trials, channel_notices

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    PreCheckoutQueryHandler,
    ChatMemberHandler,
    filters,
)

from config import TELEGRAM_TOKEN
import database
from handlers.user_handlers import (
    cmd_start,
    cmd_menu,
    cmd_mi_banca,
    cmd_mi_plantilla,
    callback_router,
)
from handlers.admin_handlers import (
    cmd_nuevo_pick,
    cmd_resultado,
    cmd_enviar_pick,
    cmd_stats,
    cmd_activar_manual,
    cmd_picks_recientes,
)
from handlers.payment_handlers import (
    handle_pre_checkout,
    handle_successful_payment,
)
from handlers.bankroll_handlers import (
    build_bankroll_conversation,
    start_bankroll_setup,
)
from handlers.sportbooks_handlers import cmd_casas
from handlers.live_handlers import (
    cmd_live,
    cmd_enviar_live,
    callback_live_placed,
    callback_live_cancel,
    callback_live_cashout,
    callback_live_kelly,
    callback_live_bookmakers,
    handle_cashout_amount,
)
from handlers import lucky, registries
from handlers.group_pick_callbacks import (
    callback_group_pick_translate,
    callback_group_pick_bookmakers,
    callback_group_pick_kelly,
)

# ──────────────────────────────────────────────
# Configuración de logging
# ──────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Registro de handlers
# ──────────────────────────────────────────────

def register_handlers(app: Application) -> None:
    """Registra todos los handlers en el orden correcto."""
    channel_notices.register(app)

    # ── ConversationHandlers (deben ir primero) ──────────────────────────────────────
    app.add_handler(build_bankroll_conversation())

    # ── Handler: Nuevo miembro en el grupo ────────────────────────────────────
    app.add_handler(ChatJoinRequestHandler(trials.request))
    app.add_handler(ChatMemberHandler(trials.membership, ChatMemberHandler.CHAT_MEMBER),group=1)
    app.add_handler(ChatMemberHandler(lucky.joined, ChatMemberHandler.CHAT_MEMBER))
    app.add_handler(CommandHandler("bienvenida", lucky.private_start, filters=filters.ChatType.PRIVATE))
    app.add_handler(CommandHandler("registros", registries.show, filters=filters.ChatType.PRIVATE))
    app.add_handler(CallbackQueryHandler(lucky.callback, pattern=r"^lg:", block=False))

    # ── Comandos de usuario ──────────────────────────────────────────────────
    app.add_handler(CommandHandler("start",            cmd_start))
    app.add_handler(CommandHandler("menu",             cmd_menu))
    app.add_handler(CommandHandler("mi_banca",         cmd_mi_banca))

    # ── Comandos de administrador ────────────────────────────────────────
    app.add_handler(CommandHandler("nuevo_pick",       cmd_nuevo_pick))
    app.add_handler(CommandHandler("resultado",        cmd_resultado))
    app.add_handler(CommandHandler("enviar_pick",      cmd_enviar_pick))
    app.add_handler(CommandHandler("stats",            cmd_stats))
    app.add_handler(CommandHandler("activar_manual",   cmd_activar_manual))
    app.add_handler(CommandHandler("picks_recientes",  cmd_picks_recientes))
    app.add_handler(CommandHandler("enviar_live",      cmd_enviar_live))

    # ── Comandos de usuario (Sportbooks, Live & Plantilla) ───────────────────
    app.add_handler(CommandHandler("casas",            cmd_casas))
    app.add_handler(CommandHandler("live",             cmd_live))
    app.add_handler(CommandHandler("mi_plantilla",     cmd_mi_plantilla))

    # ── Callbacks del grupo general (pick interactivo) ────────────────────────
    # IMPORTANTE: deben ir ANTES del callback_router general
    app.add_handler(CallbackQueryHandler(callback_group_pick_translate,  pattern=r"^group_pick_translate_"))
    app.add_handler(CallbackQueryHandler(callback_group_pick_bookmakers, pattern=r"^group_pick_bookmakers_"))
    app.add_handler(CallbackQueryHandler(callback_group_pick_kelly,      pattern=r"^group_pick_kelly_"))

    # ── Callbacks de Live Picks ────────────────────────────────────────────
    # IMPORTANTE: los handlers de live deben ir ANTES del callback_router general
    app.add_handler(CallbackQueryHandler(callback_live_kelly,      pattern=r"^live_kelly_"))
    app.add_handler(CallbackQueryHandler(callback_live_bookmakers, pattern=r"^live_bookmakers_"))
    app.add_handler(CallbackQueryHandler(callback_live_placed,     pattern=r"^live_placed_"))
    app.add_handler(CallbackQueryHandler(callback_live_cancel,     pattern=r"^live_cancel_"))
    app.add_handler(CallbackQueryHandler(callback_live_cashout,    pattern=r"^live_cashout_"))

    # ── Handlers de Pagos con Stars ────────────────────────────────────────
    app.add_handler(PreCheckoutQueryHandler(handle_pre_checkout))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, handle_successful_payment))

    # Handler de callbacks principal
    app.add_handler(CallbackQueryHandler(callback_router))

    # ── Handler de mensajes de texto: cashout amount ──────────────────────
    # Prioridad 2 (grupo -1) para que no interfiera con el ConversationHandler
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_cashout_amount),
        group=2,
    )

    logger.info("✅ Todos los handlers registrados correctamente.")


# ──────────────────────────────────────────────
# Inicialización y arranque
# ──────────────────────────────────────────────

async def post_init(application: Application) -> None:
    """Callback ejecutado tras inicializar la aplicación."""
    await database.init_db()
    await trials.init()
    application.bot_data["trial_watch"]=asyncio.create_task(trials.watch(application.bot))
    try:
        logger.info("LuckyGuy welcome ready=%s", await lucky.channel_ok(application))
    except Exception as exc:
        logger.warning("LuckyGuy permission check: %s", type(exc).__name__)
    logger.info("🤖 Bot iniciado — Sistema de gestión de banca activo.")


def main() -> None:
    from telegram.request import HTTPXRequest
    request_config = HTTPXRequest(
        connect_timeout=30.0,
        read_timeout=30.0,
        pool_timeout=15.0,
        connection_pool_size=100
    )

    app = (
        Application.builder()
        .token(TELEGRAM_TOKEN)
        .request(request_config)
        .get_updates_request(request_config)
        .post_init(post_init)
        .post_stop(trials.stop)
        .build()
    )

    register_handlers(app)

    logger.info("🚀 Arrancando el bot con polling...")
    app.run_polling(
        allowed_updates=[
            "message",
            "callback_query",
            "pre_checkout_query",
            "chat_join_request",
            "chat_member",   # ← Necesario para detectar nuevos miembros en el grupo
        ],
        drop_pending_updates=False,
    )


if __name__ == "__main__":
    main()
