# api/webapp_server.py
# Servidor FastAPI para la Telegram Mini App de LuckyGuy
# Sirve la Mini App estática y provee los endpoints de preferencias y casas de apuestas

import hashlib
import hmac
import json
import logging
import os
import sys
from pathlib import Path
from urllib.parse import parse_qsl

import aiosqlite
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Ajuste de path para importar desde el proyecto raíz
sys.path.insert(0, str(Path(__file__).parent.parent))

from api.countries_data import COUNTRIES, get_country, get_language
from api.sportsbooks_data import get_sportsbooks

# ──────────────────────────────────────────────
# Configuración
# ──────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s — %(message)s")
logger = logging.getLogger(__name__)

BOT_TOKEN: str = os.getenv("TELEGRAM_TOKEN", "")
DB_PATH: str = os.getenv("DB_PATH", "picks_bot.db")

app = FastAPI(
    title="LuckyGuy Mini App API",
    description="Backend para la Telegram Mini App de geolocalización y preferencias",
    version="1.0.0",
)

# CORS: permitir requests desde la Mini App hosteada en cualquier dominio
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────
# Validación de Telegram initData (HMAC-SHA256)
# ──────────────────────────────────────────────

def validate_telegram_init_data(init_data: str, bot_token: str) -> dict | None:
    """
    Valida el initData de Telegram WebApp según la documentación oficial.
    Retorna el dict de datos si es válido, None si es inválido.
    https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
    """
    if not bot_token or not init_data:
        return None

    try:
        parsed = dict(parse_qsl(init_data, strict_parsing=True))
        received_hash = parsed.pop("hash", None)
        if not received_hash:
            return None

        # Construir data_check_string
        data_check_string = "\n".join(
            f"{k}={v}" for k, v in sorted(parsed.items())
        )

        # Clave secreta: HMAC-SHA256("WebAppData", bot_token)
        secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
        expected_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

        if not hmac.compare_digest(expected_hash, received_hash):
            return None

        # Extraer user_id
        user_raw = parsed.get("user")
        if user_raw:
            user_data = json.loads(user_raw)
            parsed["user_id"] = user_data.get("id")

        return parsed

    except Exception as e:
        logger.warning(f"Error validando initData: {e}")
        return None


# ──────────────────────────────────────────────
# Modelos de request
# ──────────────────────────────────────────────

class PreferencesPayload(BaseModel):
    init_data: str       # Telegram WebApp initData para autenticación
    country: str         # Código ISO 3166-1 alpha-2, ej: "PE"
    language: str        # Código BCP 47, ej: "es"
    currency_code: str   # ej: "PEN"
    currency_symbol: str # ej: "S/"


# ──────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────

@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "LuckyGuy Mini App API"}


@app.get("/api/countries")
async def list_countries():
    """Retorna el catálogo completo de países."""
    return {"countries": COUNTRIES}


@app.get("/api/sportsbooks/{country_code}")
async def get_sportsbooks_for_country(country_code: str):
    """
    Retorna la lista de casas de apuestas recomendadas para el país indicado.
    Fallback a lista genérica si el país no tiene lista específica.
    """
    books = get_sportsbooks(country_code.upper())
    country_info = get_country(country_code.upper())
    return {
        "country_code": country_code.upper(),
        "country_name": country_info["name"],
        "flag": country_info["flag"],
        "sportsbooks": books,
    }


@app.post("/api/preferences")
async def save_preferences(payload: PreferencesPayload, request: Request):
    """
    Guarda las preferencias de país/idioma/moneda del usuario en la BD SQLite.
    Autentica al usuario via Telegram initData (HMAC-SHA256).
    Si el bot_token no está configurado, acepta sin validar (modo desarrollo).
    """
    # Validación de autenticidad de Telegram
    if BOT_TOKEN:
        validated = validate_telegram_init_data(payload.init_data, BOT_TOKEN)
        if validated is None:
            raise HTTPException(status_code=401, detail="Invalid Telegram initData")
        user_id = validated.get("user_id")
    else:
        # Modo desarrollo: extraer user_id del initData sin validar firma
        logger.warning("⚠️ BOT_TOKEN no configurado — saltando validación de initData")
        try:
            parsed = dict(parse_qsl(payload.init_data, strict_parsing=False))
            user_raw = parsed.get("user", "{}")
            user_data = json.loads(user_raw)
            user_id = user_data.get("id")
        except Exception:
            user_id = None

    if not user_id:
        raise HTTPException(status_code=400, detail="Cannot determine user_id from initData")

    # Validar país y obtener datos canónicos
    country_info = get_country(payload.country)
    lang_info    = get_language(payload.language)

    # Escribir en SQLite
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            # Insertar usuario si no existe (puede ser primera vez que abre el bot)
            await db.execute("""
                INSERT OR IGNORE INTO users (user_id, username)
                VALUES (?, NULL)
            """, (user_id,))

            await db.execute("""
                UPDATE users
                SET country         = ?,
                    language        = ?,
                    currency_code   = ?,
                    currency_symbol = ?
                WHERE user_id = ?
            """, (
                payload.country.upper(),
                payload.language,
                country_info["currency_code"],
                country_info["currency_symbol"],
                user_id,
            ))
            await db.commit()

        logger.info(
            f"✅ Preferencias guardadas — user_id={user_id} "
            f"country={payload.country} lang={payload.language}"
        )

        sportsbooks = get_sportsbooks(payload.country.upper())

        return {
            "success": True,
            "user_id": user_id,
            "country": payload.country.upper(),
            "country_name": country_info["name"],
            "flag": country_info["flag"],
            "language": payload.language,
            "currency_code": country_info["currency_code"],
            "currency_symbol": country_info["currency_symbol"],
            "sportsbooks": sportsbooks[:3],  # Top 3 para confirmar en la UI
        }

    except Exception as e:
        logger.error(f"❌ Error guardando preferencias: {e}")
        raise HTTPException(status_code=500, detail="Database error")


# ──────────────────────────────────────────────
# Servir la Mini App estática
# ──────────────────────────────────────────────

WEBAPP_DIR = Path(__file__).parent.parent / "webapp"

if WEBAPP_DIR.exists():
    app.mount("/", StaticFiles(directory=str(WEBAPP_DIR), html=True), name="webapp")
    logger.info(f"📁 Sirviendo Mini App desde: {WEBAPP_DIR}")
else:
    logger.warning(f"⚠️ Directorio webapp/ no encontrado: {WEBAPP_DIR}")


# ──────────────────────────────────────────────
# Arranque directo
# ──────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("WEBAPP_PORT", "8080"))
    logger.info(f"🚀 Iniciando servidor en http://0.0.0.0:{port}")
    uvicorn.run("api.webapp_server:app", host="0.0.0.0", port=port, reload=True)
