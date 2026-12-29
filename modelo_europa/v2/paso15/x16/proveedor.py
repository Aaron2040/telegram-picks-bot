"""X16. Acceso exclusivo a EU. Sin persistencia de URLs ni de respuestas originales."""
import json
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

UTC = timezone.utc
SPORT = dict(zip("ENG ESP ITA GER FRA NED POR BEL TUR DEN".split(),
                  "epl spain_la_liga italy_serie_a germany_bundesliga france_ligue_one "
                  "netherlands_eredivisie portugal_primeira_liga belgium_first_div "
                  "turkey_super_league denmark_superliga".split()))
NAMES = dict(zip(SPORT, ("Premier League","LaLiga","Serie A","Bundesliga","Ligue 1",
                         "Eredivisie","Primeira Liga","Bélgica","Süper Lig","Superliga")))


def stamp(ts):
    return datetime.fromtimestamp(ts, UTC).isoformat(timespec='milliseconds')


def month(ts):
    return stamp(ts)[:7]


def epoch(s):
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        raise ValueError("UTC")
    return int(dt.timestamp())


def connect(path):
    db = sqlite3.connect(path, timeout=4)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA synchronous=FULL")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS api(
            id INTEGER PRIMARY KEY, sent REAL, cycle TEXT, league TEXT, purpose TEXT,
            reserved INTEGER, emergency INTEGER);
        CREATE TABLE IF NOT EXISTS receipt(
            call INTEGER PRIMARY KEY, received REAL, code INTEGER, spent INTEGER,
            remaining INTEGER, used INTEGER);
        CREATE TABLE IF NOT EXISTS journal(
            id INTEGER PRIMARY KEY, at REAL, kind TEXT, info TEXT);
        CREATE INDEX IF NOT EXISTS by_kind ON journal(kind,at);
    """)
    return db


def log(db, kind, **info):
    with db:
        db.execute("INSERT INTO journal(at,kind,info) VALUES(?,?,?)",
                   (time.time(), kind, json.dumps(info, ensure_ascii=False, sort_keys=True)))


def balance(db, cycle):
    # Reservas sin acuse cuentan completas. El saldo externo limita también
    # las peticiones de otros programas que compartan la misma clave.
    normal, retry = db.execute("""
        SELECT coalesce(sum((1-emergency)*coalesce(spent,reserved)),0),
               coalesce(sum(emergency*coalesce(spent,reserved)),0)
        FROM api LEFT JOIN receipt ON api.id=receipt.call WHERE cycle=?""", (cycle,)).fetchone()
    row = db.execute("""SELECT remaining,used,received FROM receipt JOIN api ON api.id=receipt.call
                      WHERE cycle=? AND code=200 AND remaining IS NOT NULL
                      ORDER BY call DESC LIMIT 1""", (cycle,)).fetchone()
    if not row or month(row[2]) != cycle or row[0]+row[1] != 500:
        return normal, retry, 0, 0
    avail = min(480-normal-retry, row[0]-20)
    return normal, retry, max(0, min(450-normal,avail-(30-retry))), max(0,min(30-retry,avail))


class Stop(Exception):
    pass


class Temporary(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def transport(url):
    with urllib.request.build_opener(NoRedirect).open(url,timeout=7) as res:
        return res.headers, res.read()


def key_from(root):
    for line in (root/'.env').read_text(encoding='utf-8-sig').splitlines():
        m = re.fullmatch(r"""\s*(?:export\s+)?THE_ODDS_API_KEY\s*=\s*["']?([\w-]+)["']?\s*(?:#.*)?""",line)
        if m:
            return m[1]
    raise Stop("clave_ausente")


class Client:
    def __init__(self, db, key, fetch=transport):
        self.db, self.key, self.fetch = db, key, fetch

    def query(self, league, ids=(), totals=False, retry=False):
        params = {"apiKey":self.key, "dateFormat":"iso"}
        price = bool(ids)
        endpoint = "odds" if price else "events"
        cost = (2 if totals else 1) if price else 0
        if price:
            params.update(regions="eu", markets="h2h,totals" if totals else "h2h",
                          oddsFormat="decimal", eventIds=",".join(sorted(set(ids))))
        url = ("https://api.the-odds-api.com/v4/sports/soccer_"+SPORT[league]+"/"+
               endpoint+"?"+urllib.parse.urlencode(params))
        db = self.db
        with db:
            db.execute("BEGIN IMMEDIATE")
            sent = time.time()
            cycle = month(sent)
            if price:
                latest = db.execute("""SELECT code,received,remaining FROM receipt
                                     ORDER BY call DESC LIMIT 1""").fetchone()
                if not latest or latest[0]!=200 or latest[2] is None or not 0 <= sent-latest[1] < 60:
                    raise Stop("saldo_sin_verificar")
                if cost > balance(db,cycle)[3 if retry else 2]:
                    raise Stop("sin_presupuesto")
            call = db.execute("INSERT INTO api(sent,cycle,league,purpose,reserved,emergency) VALUES(?,?,?,?,?,?)",
                              (sent,cycle,league,endpoint,cost,int(retry))).lastrowid
        try:
            headers, data = self.fetch(url)
            code = 200
        except urllib.error.HTTPError as exc:
            code, headers = exc.code, exc.headers
        except Exception:
            code, headers = 0, {}
        received = time.time()
        def number(k):
            raw = headers.get("x-requests-"+k,"")
            return int(raw) if raw.isdigit() else None
        spent, left, used = map(number,("last","remaining","used"))
        with db:
            db.execute("INSERT INTO receipt VALUES(?,?,?,?,?,?)",
                       (call,received,code,spent if code==200 else None,left,used))
        if code==0 or 500<=code<600:
            raise Temporary("transitorio")
        if code!=200:
            raise Stop("http_"+str(code))
        if (None in (spent,left,used) or spent>cost or left+used!=500
                or month(received)!=cycle or received<sent):
            raise Stop("revisar_consumo")
        try:
            items = json.loads(data)
            if not isinstance(items,list):
                raise ValueError()
        except ValueError:
            raise Temporary("formato") from None
        return call, received, items
