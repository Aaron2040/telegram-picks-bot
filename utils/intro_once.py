"""One account-bound welcome shared by private Start and the channel."""
from contextlib import closing, contextmanager
import time
import sqlite3
import secrets
from pathlib import Path

DB=Path(__file__).resolve().parents[1]/"picks_bot.db"

@contextmanager
def connection():
    with closing(sqlite3.connect(DB,timeout=5)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS mini_welcome(uid INTEGER PRIMARY KEY,seen INTEGER NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS channel_intro(uid INTEGER PRIMARY KEY,entry TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS mini_language(uid INTEGER PRIMARY KEY,lang TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS intro_choice(uid INTEGER PRIMARY KEY,entry TEXT NOT NULL,lang TEXT NOT NULL)")
        yield db

def arm_test():
    """Only the configured test user, only the next channel join."""
    from handlers.trials import TEST
    from config import ADMIN_CHAT_ID
    if not TEST or TEST==ADMIN_CHAT_ID:
        raise RuntimeError("No distinct test account")
    with connection() as db:
        db.execute("INSERT OR REPLACE INTO channel_intro VALUES(?,?)",(TEST,"next"))

def channel_entry(uid,joined=False,verified_member=False,*,private_request=False):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT entry FROM channel_intro WHERE uid=?",(uid,)).fetchone()
        if row and row[0]=="next":
            if not joined:
                return None
            db.execute("DELETE FROM mini_welcome WHERE uid=?",(uid,))
        elif db.execute("SELECT 1 FROM mini_welcome WHERE uid=?",(uid,)).fetchone():
            return None
        elif row:
            return row[0]
        elif not (joined or verified_member or private_request):
            return None
        entry="welcome_"+secrets.token_hex(12)
        db.execute("DELETE FROM intro_choice WHERE uid=?",(uid,))
        db.execute("INSERT OR REPLACE INTO channel_intro VALUES(?,?)",(uid,entry))
        return entry

def returning_card(uid):
    """Reuse the current card without creating another first visit."""
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM mini_welcome WHERE uid=? AND NOT EXISTS "
                          "(SELECT 1 FROM channel_intro WHERE uid=?)",(uid,uid)).fetchone():
            return None
        row=db.execute("SELECT entry FROM intro_choice WHERE uid=?",(uid,)).fetchone()
        if row:
            return row[0]
        entry="welcome_"+secrets.token_hex(12)
        db.execute("INSERT INTO intro_choice VALUES(?,?,COALESCE("
                   "(SELECT lang FROM mini_language WHERE uid=?),''))",(uid,entry,uid))
        return entry

def eligible(uid,entry):
    """An account-bound invitation or a previous introduction grants welcome access only."""
    with connection() as db:
        return bool(db.execute(
            "SELECT 1 FROM mini_welcome WHERE uid=? UNION ALL "
            "SELECT 1 FROM channel_intro WHERE uid=? AND entry=? AND entry!='next'",
            (uid,uid,entry)).fetchone())

def pending(uid,entry):
    if not entry.startswith("welcome_"):
        return False
    with connection() as db:
        return bool(db.execute("SELECT 1 FROM channel_intro WHERE uid=? AND entry=? AND NOT EXISTS "
                               "(SELECT 1 FROM mini_welcome WHERE uid=?)",(uid,entry,uid)).fetchone())

def _editable(db,uid,entry):
    # Only the current card is valid, including after the first viewing.
    return entry.startswith("welcome_") and bool(db.execute(
        "SELECT 1 FROM channel_intro WHERE uid=? AND entry=? UNION ALL "
        "SELECT 1 FROM intro_choice JOIN mini_welcome USING(uid) "
        "WHERE uid=? AND entry=? AND NOT EXISTS (SELECT 1 FROM channel_intro WHERE uid=?)",
        (uid,entry,uid,entry,uid)).fetchone())

def editable(uid,entry):
    with connection() as db:
        return _editable(db,uid,entry)

def choose(uid,entry,lang):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        if not _editable(db,uid,entry):
            return False
        db.execute("INSERT OR REPLACE INTO intro_choice VALUES(?,?,?)",(uid,entry,lang))
        db.execute("INSERT OR REPLACE INTO mini_language VALUES(?,?)",(uid,lang))
        return True

def choice(uid,entry):
    with connection() as db:
        row=db.execute("SELECT lang FROM intro_choice WHERE uid=? AND entry=?",(uid,entry)).fetchone()
        return row[0] if row else None

def consume(uid,entry):
    if not entry.startswith("welcome_"):
        raise ValueError
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("DELETE FROM channel_intro WHERE uid=? AND entry=?",(uid,entry)).rowcount!=1:
            if _editable(db,uid,entry):
                return
            raise ValueError
        db.execute("INSERT OR IGNORE INTO intro_choice VALUES(?,?,?)",(uid,entry,""))
        db.execute("INSERT INTO mini_welcome VALUES(?,?)",(uid,int(time.time())))

def preference(uid):
    with connection() as db:
        row=db.execute("SELECT lang FROM mini_language WHERE uid=?",(uid,)).fetchone()
        return row[0] if row else None

def save(uid,lang):
    with connection() as db:
        db.execute("INSERT OR REPLACE INTO mini_language VALUES(?,?)",(uid,lang))
