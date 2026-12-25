"""Offline demo only. No real accounts, payments, providers or Telegram traffic."""
import json
import sqlite3
import time
from contextlib import closing
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "tmp" / "market-demo.db"
PORT = 8766
BOOKS = {"pe": ["Andes", "Pacífico", "Sol"], "mx": ["Norte", "Golfo"], "es": ["Costa", "Sierra"]}
PICKS = {"live": "Más de 2,5 goles · Partido completo", "pre": "Victoria local · Tiempo reglamentario"}
STATES = ["open", "changed", "suspended", "other", "stale", "missing"]
TTL = {"live": 40, "pre": 60}


def setup():
    DB.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DB)) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS purchases(
            uid TEXT, event TEXT, paid INTEGER, price REAL, created INTEGER,
            PRIMARY KEY(uid,event));
        CREATE TABLE IF NOT EXISTS feed(
            event TEXT PRIMARY KEY, scenario TEXT, version INTEGER, updated INTEGER);
        """)


def simulate(data):
    uid, event, action = data["uid"], data["event"], data["action"]
    if uid not in BOOKS or event not in PICKS or action not in ("view","change","buy","reset"):
        raise ValueError
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        now = int(time.time())
        state, version, updated = db.execute(
            "SELECT scenario,version,updated FROM feed WHERE event=?", (event,)
        ).fetchone() or ("open", 0, 0)
        if action == "reset":
            db.execute("DELETE FROM purchases WHERE uid=?", (uid,))
        if action == "change":
            state = data["scenario"]
            if state not in STATES:
                raise ValueError
            version += 1
            updated = now
        # Shared simulated provider snapshot. An outage never refreshes stale data.
        if now-updated >= TTL[event] and state != "stale":
            updated = now
            version += 1
        db.execute("REPLACE INTO feed VALUES (?,?,?,?)", (event,state,version,updated))
        price = (1.87 if event == "live" else 2.12) - (0.18 if state=="changed" else 0)
        rows = []
        for index, name in enumerate(BOOKS[uid]):
            status = state
            if state in ("open","changed"):
                status = "open" if index == (1 if uid=="mx" else 0) else ("other" if index==1 else "suspended")
            rows.append(dict(name=name,status=status,odds=round(price,2) if status=="open" else None))
        available = any(row["status"]=="open" for row in rows)
        balance = (5 if uid=="mx" else 10) - db.execute(
            "SELECT coalesce(sum(paid),0) FROM purchases WHERE uid=?", (uid,)
        ).fetchone()[0]
        owned = db.execute("SELECT 1 FROM purchases WHERE uid=? AND event=?", (uid,event)).fetchone()
        full = uid=="es"
        note = ""
        if action=="buy":
            if owned or full:
                note = "Ya tienes acceso. Sin descuento adicional."
            elif not available:
                note = "Mercado sin confirmar. Saldo intacto."
            elif data.get("version") != version:
                note = "La oferta cambió. Revisa la nueva cuota antes de confirmar. Saldo intacto."
            elif balance < 5:
                note = "Saldo insuficiente. Sin descuento."
            else:
                db.execute("INSERT INTO purchases VALUES(?,?,?,?,?)",(uid,event,5,round(price,2),now))
                balance -= 5
                owned = True
                note = "Jugada desbloqueada por 5 créditos de prueba."
        history = db.execute("SELECT event,paid,price,created FROM purchases WHERE uid=? ORDER BY created DESC",(uid,)).fetchall()
        return dict(balance=balance, full=full, tip=PICKS[event] if owned or full else None,
                    rows=rows, available=available, scenario=state, version=version, note=note,
                    age=now-updated+(90 if state=="stale" else 0),ttl=TTL[event],history=history)


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path!="/simulate" or self.headers.get("Origin")!=f"http://127.0.0.1:{PORT}" or self.headers.get_content_type()!="application/json":
            return self.send_error(403)
        try:
            length=int(self.headers["Content-Length"])
            if not 0<length<2048:
                raise ValueError
            result=simulate(json.loads(self.rfile.read(length)))
        except (TypeError,KeyError,ValueError):
            return self.send_error(400)
        payload=json.dumps(result).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__=="__main__":
    setup()
    ThreadingHTTPServer(("127.0.0.1",PORT),partial(Handler,directory=str(ROOT/"webapp"/"wallet"))).serve_forever()

