# database.py
# Funciones de inicialización y operaciones CRUD con SQLite usando aiosqlite

import aiosqlite
import logging
from datetime import datetime
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)

DB_PATH = "picks_bot.db"

# Símbolo de moneda (se usa en mensajes, no en la BD)
CURRENCY = "$"

_global_db = None

@asynccontextmanager
async def get_db():
    global _global_db
    if _global_db is None:
        _global_db = await aiosqlite.connect(DB_PATH)
    yield _global_db


async def init_db() -> None:
    """Crea todas las tablas necesarias si no existen. Añade columnas nuevas si ya existía la BD."""
    async with get_db() as db:

        # ── Tabla users (extendida con campos de banca) ──────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id          INTEGER PRIMARY KEY,
                username         TEXT,
                has_paid         BOOLEAN  DEFAULT 0,
                joined_date      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                initial_bankroll REAL     DEFAULT NULL,
                current_bankroll REAL     DEFAULT NULL,
                bankroll_set     BOOLEAN  DEFAULT 0,
                livepicks_joined BOOLEAN  DEFAULT 0
            )
        """)

        # Migración suave: añadir columnas nuevas si la tabla ya existía sin ellas
        existing_cols = await _get_columns(db, "users")
        for col, definition in [
            ("initial_bankroll", "REAL DEFAULT NULL"),
            ("current_bankroll", "REAL DEFAULT NULL"),
            ("bankroll_set",     "BOOLEAN DEFAULT 0"),
            ("country",          "TEXT DEFAULT 'OTHER'"),
            ("language",         "TEXT DEFAULT 'en'"),
            ("currency_code",    "TEXT DEFAULT 'USD'"),
            ("currency_symbol",  "TEXT DEFAULT '$'"),
            ("livepicks_joined", "BOOLEAN DEFAULT 0"),
        ]:
            if col not in existing_cols:
                await db.execute(f"ALTER TABLE users ADD COLUMN {col} {definition}")

        # ── Tabla picks ──────────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS picks (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT    NOT NULL,
                odds        REAL    NOT NULL,
                confidence  REAL    NOT NULL,
                result      TEXT    DEFAULT NULL,   -- 'win' | 'loss' | NULL (pendiente)
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Migración: añadir columnas nuevas para imágenes y enlaces
        existing_picks_cols = await _get_columns(db, "picks")
        for col, definition in [
            ("photo_file_id",   "TEXT DEFAULT NULL"),
            ("bookmaker_links", "TEXT DEFAULT NULL"),
        ]:
            if col not in existing_picks_cols:
                await db.execute(f"ALTER TABLE picks ADD COLUMN {col} {definition}")

        # ── Tabla user_bets ──────────────────────────────────────────────
        # Registra qué sugerencia recibió cada usuario por cada pick
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_bets (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id          INTEGER NOT NULL,
                pick_id          INTEGER NOT NULL,
                low_risk_amount  REAL    DEFAULT 0,
                mid_risk_amount  REAL    DEFAULT 0,
                high_risk_amount REAL    DEFAULT 0,
                chosen_risk      TEXT    DEFAULT 'medio',  -- nivel asumido al liquidar
                bankroll_at_time REAL    DEFAULT 0,
                created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (pick_id) REFERENCES picks(id)
            )
        """)

        await db.commit()
    logger.info("✅ Base de datos inicializada / migrada correctamente.")


async def _get_columns(db: aiosqlite.Connection, table: str) -> list[str]:
    """Retorna los nombres de columnas de una tabla."""
    async with db.execute(f"PRAGMA table_info({table})") as cur:
        rows = await cur.fetchall()
    return [row[1] for row in rows]


# ──────────────────────────────────────────────
# OPERACIONES DE USUARIO
# ──────────────────────────────────────────────

async def register_user(user_id: int, username: str | None) -> None:
    """Registra al usuario en la BD si aún no existe."""
    async with get_db() as db:
        await db.execute(
            """
            INSERT OR IGNORE INTO users (user_id, username, has_paid, joined_date, bankroll_set)
            VALUES (?, ?, 0, ?, 0)
            """,
            (user_id, username or "unknown", datetime.utcnow().isoformat()),
        )
        await db.commit()
    logger.debug(f"Usuario registrado/verificado: {user_id} (@{username})")


async def set_user_paid(user_id: int) -> None:
    """Marca al usuario como suscriptor pagado."""
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET has_paid = 1 WHERE user_id = ?",
            (user_id,),
        )
        await db.commit()
    logger.info(f"💰 Pago registrado para user_id={user_id}")


async def set_user_livepicks_joined(user_id: int) -> None:
    """Marca que el usuario ya se unió al canal LivePicks."""
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET livepicks_joined = 1 WHERE user_id = ?",
            (user_id,),
        )
        await db.commit()
    logger.info(f"🔗 LivePicks joined para user_id={user_id}")


async def set_bankroll(user_id: int, amount: float) -> None:
    """Establece (o actualiza) la banca inicial y actual del usuario."""
    async with get_db() as db:
        # Si ya tiene banca, solo actualizamos; si no, inicializamos ambas
        row = await _fetch_one(db, "SELECT bankroll_set FROM users WHERE user_id = ?", (user_id,))
        if row and row[0]:
            # Ya tenía banca → solo actualizamos la actual (no la inicial)
            await db.execute(
                "UPDATE users SET current_bankroll = ? WHERE user_id = ?",
                (amount, user_id),
            )
        else:
            # Primera vez → establecemos banca inicial y actual
            await db.execute(
                """UPDATE users
                   SET initial_bankroll = ?, current_bankroll = ?, bankroll_set = 1
                   WHERE user_id = ?""",
                (amount, amount, user_id),
            )
        await db.commit()
    logger.info(f"🏦 Banca establecida: user_id={user_id}, monto={amount}")


async def update_bankroll(user_id: int, delta: float) -> float:
    """
    Suma `delta` a la banca actual del usuario (puede ser negativo si pierde).
    Retorna la nueva banca.
    """
    async with get_db() as db:
        row = await _fetch_one(db, "SELECT current_bankroll FROM users WHERE user_id = ?", (user_id,))
        if row is None or row[0] is None:
            return 0.0
        new_bankroll = max(0.0, row[0] + delta)
        await db.execute(
            "UPDATE users SET current_bankroll = ? WHERE user_id = ?",
            (new_bankroll, user_id),
        )
        await db.commit()
    return new_bankroll


async def get_user(user_id: int) -> dict | None:
    """Retorna todos los datos del usuario, o None si no existe."""
    async with get_db() as db:
        async with db.execute(
            """SELECT user_id, username, has_paid, joined_date,
                      initial_bankroll, current_bankroll, bankroll_set,
                      country, language, currency_code, currency_symbol, livepicks_joined
               FROM users WHERE user_id = ?""",
            (user_id,),
        ) as cursor:
            row = await cursor.fetchone()
    if row is None:
        return None
    return {
        "user_id":          row[0],
        "username":         row[1],
        "has_paid":         bool(row[2]),
        "joined_date":      row[3],
        "initial_bankroll": row[4],
        "current_bankroll": row[5],
        "bankroll_set":     bool(row[6]),
        "country":          row[7] or "OTHER",
        "language":         row[8] or "en",
        "currency_code":    row[9] or "USD",
        "currency_symbol":  row[10] or "$",
        "livepicks_joined": bool(row[11]),
    }


async def update_user_preferences(
    user_id: int,
    country: str | None = None,
    language: str | None = None,
    currency_code: str | None = None,
    currency_symbol: str | None = None,
) -> None:
    """Actualiza país, idioma y/o moneda del usuario."""
    async with get_db() as db:
        user = await get_user(user_id)
        if not user:
            return
        new_country = country if country is not None else user["country"]
        new_lang = language if language is not None else user["language"]
        new_code = currency_code if currency_code is not None else user["currency_code"]
        new_sym = currency_symbol if currency_symbol is not None else user["currency_symbol"]

        await db.execute(
            """UPDATE users
               SET country = ?, language = ?, currency_code = ?, currency_symbol = ?
               WHERE user_id = ?""",
            (new_country, new_lang, new_code, new_sym, user_id),
        )
        await db.commit()
    logger.info(f"🌐 Preferencias actualizadas: user_id={user_id}, country={country}, lang={language}, currency={currency_code}")


async def get_all_paid_users() -> list[int]:
    """Retorna lista de user_id de suscriptores activos."""
    async with get_db() as db:
        async with db.execute("SELECT user_id FROM users WHERE has_paid = 1") as cursor:
            rows = await cursor.fetchall()
    return [row[0] for row in rows]


async def get_all_users() -> list[int]:
    """Retorna lista de user_id de todos los usuarios registrados."""
    async with get_db() as db:
        async with db.execute("SELECT user_id FROM users") as cursor:
            rows = await cursor.fetchall()
    return [row[0] for row in rows]


async def get_all_paid_users_with_bankroll() -> list[dict]:
    """Retorna user_id + datos de banca + prefs de todos los suscriptores activos."""
    async with get_db() as db:
        async with db.execute(
            """SELECT user_id, current_bankroll, bankroll_set, language, currency_symbol, currency_code
               FROM users WHERE has_paid = 1"""
        ) as cursor:
            rows = await cursor.fetchall()
    return [
        {
            "user_id": r[0],
            "current_bankroll": r[1],
            "bankroll_set": bool(r[2]),
            "language": r[3] or "en",
            "currency_symbol": r[4] or "$",
            "currency_code": r[5] or "USD",
        }
        for r in rows
    ]


async def get_all_users_with_bankroll() -> list[dict]:
    """Retorna user_id + datos de banca + prefs de todos los usuarios registrados."""
    async with get_db() as db:
        async with db.execute(
            """SELECT user_id, current_bankroll, bankroll_set, language, currency_symbol, currency_code
               FROM users"""
        ) as cursor:
            rows = await cursor.fetchall()
    return [
        {
            "user_id": r[0],
            "current_bankroll": r[1],
            "bankroll_set": bool(r[2]),
            "language": r[3] or "en",
            "currency_symbol": r[4] or "$",
            "currency_code": r[5] or "USD",
        }
        for r in rows
    ]


async def get_stats() -> dict:
    """Retorna estadísticas globales de la BD."""
    async with get_db() as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cur:
            total = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM users WHERE has_paid = 1") as cur:
            paid = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM users WHERE bankroll_set = 1") as cur:
            with_bankroll = (await cur.fetchone())[0]
        async with db.execute("SELECT AVG(current_bankroll) FROM users WHERE bankroll_set = 1") as cur:
            avg_bankroll = (await cur.fetchone())[0] or 0.0
    return {
        "total_users":    total,
        "paid_users":     paid,
        "with_bankroll":  with_bankroll,
        "avg_bankroll":   avg_bankroll,
    }


# ──────────────────────────────────────────────
# OPERACIONES DE PICKS
# ──────────────────────────────────────────────

async def save_pick(description: str, odds: float, confidence: float, photo_file_id: str | None = None, bookmaker_links: str | None = None) -> int:
    """Guarda un nuevo pick en la BD y retorna su ID."""
    async with get_db() as db:
        cursor = await db.execute(
            "INSERT INTO picks (description, odds, confidence, photo_file_id, bookmaker_links) VALUES (?, ?, ?, ?, ?)",
            (description, odds, confidence, photo_file_id, bookmaker_links),
        )
        await db.commit()
        pick_id = cursor.lastrowid
    logger.info(f"📌 Pick guardado: id={pick_id}, odds={odds}, conf={confidence}%")
    return pick_id


async def get_pick(pick_id: int) -> dict | None:
    """Retorna los datos de un pick."""
    async with get_db() as db:
        async with db.execute(
            "SELECT id, description, odds, confidence, result, created_at, photo_file_id, bookmaker_links FROM picks WHERE id = ?",
            (pick_id,),
        ) as cursor:
            row = await cursor.fetchone()
    if row is None:
        return None
    return {
        "id":              row[0],
        "description":     row[1],
        "odds":            row[2],
        "confidence":      row[3],
        "result":          row[4],
        "created_at":      row[5],
        "photo_file_id":   row[6],
        "bookmaker_links": row[7],
    }


async def get_recent_picks(limit: int = 10) -> list[dict]:
    """Retorna los últimos N picks."""
    async with get_db() as db:
        async with db.execute(
            "SELECT id, description, odds, confidence, result, created_at, photo_file_id, bookmaker_links FROM picks ORDER BY id DESC LIMIT ?",
            (limit,),
        ) as cursor:
            rows = await cursor.fetchall()
    return [
        {
            "id":              r[0],
            "description":     r[1],
            "odds":            r[2],
            "confidence":      r[3],
            "result":          r[4],
            "created_at":      r[5],
            "photo_file_id":   r[6],
            "bookmaker_links": r[7],
        }
        for r in rows
    ]


async def set_pick_result(pick_id: int, result: str) -> None:
    """Actualiza el resultado de un pick ('win' | 'loss')."""
    async with get_db() as db:
        await db.execute(
            "UPDATE picks SET result = ? WHERE id = ?",
            (result, pick_id),
        )
        await db.commit()


# ──────────────────────────────────────────────
# OPERACIONES DE APUESTAS POR USUARIO
# ──────────────────────────────────────────────

async def save_user_bet(
    user_id: int,
    pick_id: int,
    low_risk: float,
    mid_risk: float,
    high_risk: float,
    bankroll_at_time: float,
    chosen_risk: str = "medio",
) -> None:
    """Guarda el registro de sugerencia enviada al usuario para un pick."""
    async with get_db() as db:
        await db.execute(
            """INSERT OR REPLACE INTO user_bets
               (user_id, pick_id, low_risk_amount, mid_risk_amount, high_risk_amount,
                chosen_risk, bankroll_at_time)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, pick_id, low_risk, mid_risk, high_risk, chosen_risk, bankroll_at_time),
        )
        await db.commit()


async def get_users_for_pick_settlement(pick_id: int) -> list[dict]:
    """
    Retorna todos los usuarios que recibieron el pick, junto con sus datos
    de apuesta y banca, para liquidar el resultado.
    """
    async with get_db() as db:
        async with db.execute(
            """SELECT ub.user_id, ub.low_risk_amount, ub.mid_risk_amount,
                      ub.high_risk_amount, ub.chosen_risk, ub.bankroll_at_time,
                      u.current_bankroll
               FROM user_bets ub
               JOIN users u ON u.user_id = ub.user_id
               WHERE ub.pick_id = ?""",
            (pick_id,),
        ) as cursor:
            rows = await cursor.fetchall()
    return [
        {
            "user_id":         r[0],
            "low_risk_amount":  r[1],
            "mid_risk_amount":  r[2],
            "high_risk_amount": r[3],
            "chosen_risk":      r[4],
            "bankroll_at_time": r[5],
            "current_bankroll": r[6],
        }
        for r in rows
    ]


async def get_user_performance(user_id: int) -> dict:
    """
    Calcula las estadísticas de rendimiento del usuario:
    picks recibidos, ganados, perdidos, ROI acumulado.
    """
    async with get_db() as db:
        async with db.execute(
            """SELECT p.result, ub.chosen_risk,
                      ub.low_risk_amount, ub.mid_risk_amount, ub.high_risk_amount,
                      p.odds
               FROM user_bets ub
               JOIN picks p ON p.id = ub.pick_id
               WHERE ub.user_id = ? AND p.result IS NOT NULL""",
            (user_id,),
        ) as cursor:
            rows = await cursor.fetchall()

        async with db.execute(
            "SELECT COUNT(*) FROM user_bets WHERE user_id = ?", (user_id,)
        ) as cur:
            total_received = (await cur.fetchone())[0]

    wins = losses = 0
    total_wagered = 0.0
    total_profit = 0.0

    for r in rows:
        result, chosen_risk, low, mid, high, odds = r
        amount_map = {"bajo": low, "medio": mid, "alto": high}
        amount = amount_map.get(chosen_risk, mid)

        if result == "win":
            wins += 1
            total_profit += amount * (odds - 1)
            total_wagered += amount
        elif result == "loss":
            losses += 1
            total_profit -= amount
            total_wagered += amount

    roi = (total_profit / total_wagered * 100) if total_wagered > 0 else 0.0

    return {
        "total_received": total_received,
        "settled":        wins + losses,
        "wins":           wins,
        "losses":         losses,
        "total_profit":   total_profit,
        "total_wagered":  total_wagered,
        "roi":            roi,
        "win_rate":       (wins / (wins + losses) * 100) if (wins + losses) > 0 else 0.0,
    }


# ──────────────────────────────────────────────
# HELPER INTERNO
# ──────────────────────────────────────────────

async def _fetch_one(db: aiosqlite.Connection, sql: str, params: tuple = ()):
    async with db.execute(sql, params) as cur:
        return await cur.fetchone()


async def get_user_picks_history(user_id: int) -> list:
    """
    Retorna el historial completo de picks recibidos por un usuario,
    con todos los datos necesarios para generar el Excel de banca.
    """
    async with get_db() as db:
        async with db.execute(
            """SELECT
                   p.id           AS pick_id,
                   p.description,
                   p.odds,
                   p.confidence,
                   p.result,
                   p.created_at,
                   ub.low_risk_amount,
                   ub.mid_risk_amount,
                   ub.high_risk_amount,
                   ub.chosen_risk,
                   ub.bankroll_at_time
               FROM user_bets ub
               JOIN picks p ON p.id = ub.pick_id
               WHERE ub.user_id = ?
               ORDER BY ub.created_at ASC""",
            (user_id,),
        ) as cursor:
            rows = await cursor.fetchall()
    return [
        {
            "pick_id":          r[0],
            "description":      r[1],
            "odds":             r[2],
            "confidence":       r[3],
            "result":           r[4],
            "created_at":       r[5],
            "low":              r[6],
            "mid":              r[7],
            "high":             r[8],
            "chosen_risk":      r[9],
            "bankroll_at_time": r[10],
        }
        for r in rows
    ]
