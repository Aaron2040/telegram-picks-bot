# config.py
# Carga de variables de entorno para el bot de Telegram

import os
from dotenv import load_dotenv

load_dotenv()

# Token del bot proporcionado por @BotFather
TELEGRAM_TOKEN: str = os.getenv("TELEGRAM_TOKEN", "")

# Chat ID del administrador (puede ser un número entero)
ADMIN_CHAT_ID: int = int(os.getenv("ADMIN_CHAT_ID", "0"))

# Precio de la suscripción en Telegram Stars (XTR)
SUBSCRIPTION_PRICE_STARS: int = int(os.getenv("SUBSCRIPTION_PRICE_STARS", "100"))

# Nombre y descripción del producto para la factura
PRODUCT_TITLE: str = "Suscripción Premium - Live Picks"
PRODUCT_DESCRIPTION: str = (
    "Acceso completo a picks deportivos en vivo 24/7. "
    "Recibe alertas y picks con sugerencias de banca personalizadas directamente en este chat."
)

# ── Canales de Telegram ──────────────────────────────────────────────────
# Dejar en 0 para deshabilitar publicación automática
GENERAL_CHANNEL_ID: int = int(os.getenv("GENERAL_CHANNEL_ID", "0"))
LIVEPICKS_CHANNEL_ID: int = int(os.getenv("LIVEPICKS_CHANNEL_ID", "0"))

# Ruta local de la imagen de bienvenida
WELCOME_IMAGE_PATH: str = os.getenv("WELCOME_IMAGE_PATH", "assets/welcome.jpg")

# Enlace de invitación al canal general LuckyBoy (opcional, si no se puede auto-generar)
GENERAL_CHANNEL_INVITE_LINK: str = os.getenv("GENERAL_CHANNEL_INVITE_LINK", "")

# WEBAPP_URL eliminado - Bot 100% Nativo de Telegram
# Validación básica al arrancar
if not TELEGRAM_TOKEN:
    raise ValueError("❌ TELEGRAM_TOKEN no está definido en el archivo .env")

if ADMIN_CHAT_ID == 0:
    raise ValueError("❌ ADMIN_CHAT_ID no está definido en el archivo .env")
