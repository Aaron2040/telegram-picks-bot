"""X16. Consultas manuales. No registra las claves, las URL ni las respuestas."""
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time

from dotenv import dotenv_values
import requests

ROOT = Path(os.environ.get("X16_HOME", Path(__file__).resolve().parents[4]))
LOG = ROOT / "tmp" / "x16-consumo-local.jsonl"
ENV = dotenv_values(ROOT / ".env", interpolate=False)
OD, AF = ((ENV.get(k) or "").strip() for k in ("THE_ODDS_API_KEY", "API_FOOTBALL_KEY"))
if not OD or not AF:
    raise SystemExit("Falta una clave en .env")
URL = {"A": "https://api.the-odds-api.com/v4/", "B": "https://v3.football.api-sports.io/"}


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def query(src, route, label, **params):
    # Una ejecución a la vez. Reservar el coste aun si hay error de red.
    LOG.parent.mkdir(exist_ok=True, parents=True)
    log = [json.loads(l) for l in LOG.read_text().splitlines()] if LOG.exists() else []
    prior = {r["label"]: r for r in log if r["src"] == src}
    if label in prior:
        raise SystemExit("Ya consultado " + label)
    if src == "B":
        cost = 1
        recent = [r["time"] for r in prior.values() if time.time()-r["time"] < 61]
        if len(recent) >= 8:
            time.sleep(max(0, 62 + min(recent) - time.time()))
    elif route == "sports" or route.endswith("/events"):
        cost = 0
    elif route.endswith("/markets"):
        cost = len(params["regions"].split(","))
    elif route.endswith("/odds"):
        cost = len(params["regions"].split(","))*len(params["markets"].split(","))
    else:
        raise ValueError("Ruta no autorizada")
    if src == "A" and "," in params.get("regions", ""):
        raise SystemExit("Solo una región por consulta")
    if sum(r["cost"] for r in prior.values()) + cost > {"A": 30, "B": 20}[src]:
        raise SystemExit("Presupuesto agotado")
    row = dict(src=src, label=label, cost=cost, time=time.time(), utc=utc())

    def log_row():
        with LOG.open("a", encoding="ascii") as f:
            f.write(json.dumps(row) + "\n")

    log_row()
    hdr = {}
    if src == "A":
        params["apiKey"] = OD
    else:
        hdr["x-apisports-key"] = AF
    try:
        response = requests.get(URL[src]+route, params=params, headers=hdr,
                                timeout=(6, 15), allow_redirects=False)
        h = response.headers
        if src == "A" and h.get("x-requests-last", "").isdigit():
            row["cost"] = int(h["x-requests-last"])
        row["http"] = response.status_code
        row["remaining"] = h.get("x-requests-remaining" if src=="A" else "x-ratelimit-requests-remaining")
        log_row()
        print(label, row["http"], row["cost"], row["remaining"], flush=True)
        if src == "A" and not h.get("x-requests-last", "").isdigit():
            raise SystemExit("Consumo no confirmado. Se conserva la reserva")
        if row["cost"] > cost or response.status_code != 200:
            raise SystemExit("Detenido por estado o consumo inesperado")
        data = response.json()
    except Exception as exc:
        raise SystemExit("Error de consulta " + type(exc).__name__) from None
    if src == "B":
        errors = data.get("errors")
        if errors:
            message = str(errors).lower()
            if "season" in message and ("plan" in message or "access" in message):
                print("Temporada restringida por plan")
            import re
            print("Diagnóstico", [w for w in ("plan","season","date","limit","access","free","league",
                                        "available","current","range","token","key","permission",
                                        "parameter","internal","requests") if w in message],
                  sorted(set(re.findall(r"\b20[0-3][0-9]\b",message))))
            return None
        return data["response"]
    return data


def check():
    status = query("B", "status", "estado")
    if not status or status["subscription"]["plan"].lower() != "free" or not status["subscription"]["active"]:
        raise SystemExit("No se confirmó una suscripción gratuita activa")
    print("Gratis", status["subscription"]["plan"].lower()=="free",
          "activa", status["subscription"]["active"], "limite", status["requests"]["limit_day"])
    sports = query("A", "sports", "catalogo", all="true")
    print([s["key"] for s in sports if s["key"].startswith("soccer_") and
           any(x in s["key"] for x in ("epl","spain","italy","germany","france","netherlands",
                                         "portugal","belgium","turkey","denmark"))])


# Orden de modelo_europa/actual.py
LEAGUES = {
    39: "epl", 140: "spain_la_liga", 135: "italy_serie_a",
    78: "germany_bundesliga", 61: "france_ligue_one", 88: "netherlands_eredivisie",
    94: "portugal_primeira_liga", 144: "belgium_first_div",
    203: "turkey_super_league", 119: "denmark_superliga"
}


def coverage():
    rows = query("B", "leagues", "ligas") or []
    for row in rows:
        league = row["league"]
        if league["id"] in LEAGUES:
            print(league["id"], row["country"]["name"], league["name"],
                  [(s["year"], s["current"], s["coverage"]["fixtures"]) for s in row["seasons"]
                   if s["year"] == 2026 or s["current"]])
    fixtures = query("B", "fixtures", "temporada", league=39, season=2026)
    print("2026/27", None if fixtures is None else len(fixtures))
    live = query("B", "fixtures", "directo", live="all")
    print("En juego", None if live is None else len(live),
          [f["league"]["id"] for f in live or [] if f["league"]["id"] in LEAGUES])


def live_test():
    games = query("B", "fixtures", "en-curso", live="all") or []
    games = [g for g in games if g["fixture"]["status"]["short"] in ("1H", "2H", "ET")]
    if not games:
        print("Sin partido en juego")
        return
    def priority(g):
        return (g["league"]["id"] in LEAGUES, len(g.get("events") or []))
    g = max(games, key=priority)
    print("En ligas V2", priority(g)[0], "eventos", priority(g)[1], "campos", sorted(g))
    fid = g["fixture"]["id"]
    prev = None
    for i in range(3):
        if i:
            time.sleep(31)
        rows = query("B", "fixtures", "muestra"+str(i), id=fid)
        if not rows:
            print("Sin detalle de partido")
            break
        r = rows[0]
        stats = [v for t in r.get("statistics", []) for v in t["statistics"]]
        ev = r.get("events", [])
        print(utc(),r["fixture"]["status"]["short"], "minuto", r["fixture"]["status"]["elapsed"],
              "eventos", len(ev), "stats", len(stats), "cambio eventos/stats",
              None if prev is None else (prev[0]!=ev,prev[1]!=stats),flush=True)
        prev = (ev,stats)
        if not i:
            print("Campos", sorted(r), "Presentes", sorted(set(x["type"] for x in stats if x["value"] is not None)),
                  "Nulos",sorted(set(x["type"] for x in stats if x["value"] is None)))
            print("Tipos", Counter(e["type"] for e in ev))


def odds():
    eu = set()
    times = Counter()
    ids = []
    for short in LEAGUES.values():
        path = "sports/soccer_" + short
        rows = query("A", path+"/odds", short, regions="eu", markets="h2h,totals")
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        upcoming = sorted((r for r in rows if r["commence_time"] > now), key=lambda r:r["commence_time"])
        counts = Counter()
        for r in upcoming:
            types = set()
            for b in r["bookmakers"]:
                eu.add(b["key"])
                for m in b["markets"]:
                    outcomes = [o for o in m["outcomes"] if (o.get("price") or 0)>1]
                    names = {o["name"] for o in outcomes}
                    if m["key"]=="h2h" and {r["home_team"],r["away_team"],"Draw"} <= names:
                        types.add("1X2")
                    if m["key"]=="totals" and {"Over","Under"} <= {o["name"] for o in outcomes if o.get("point")==2.5}:
                        types.add("2.5")
                    for o in outcomes:
                        times[bool(b.get("last_update")),bool(m.get("last_update")),bool(o.get("last_update"))]+=1
            counts.update(types)
            counts["both"]+=len(types)==2
        print(short, len(rows),len(upcoming),dict(counts))
        if not upcoming:
            continue
        ids.append((short, upcoming[0]["id"]))
    print("horas",times)
    print("EU precios", sorted(eu))
    return ids


def markets(ids):
    # Consultas individuales de catálogo para una muestra regional acotada.
    for (short, eid), region in zip(ids, ("uk","us","au","fr","de","se","ca","fi","us2","us_ex")):
        detail = query("A","sports/soccer_"+short+"/events/"+eid+"/markets",
                       short+"-mercados-"+region, regions=region)
        books = detail.get("bookmakers", [])
        keys = {m["key"] for b in books for m in b["markets"]}
        print(region, "casas", sorted(b["key"] for b in books),
              "mercados", sorted(k for k in keys if "corner" in k or "card" in k),
              "sin hora",sum(not m.get("last_update") for b in books for m in b["markets"]))


def control():
    # Un día finalizado de una temporada accesible. Solo esquema y nulos.
    fixtures = query("B", "fixtures", "control-fecha", date="2024-09-22")
    if not fixtures:
        return
    samples = {}
    for f in fixtures:
        lid = f["league"]["id"]
        if lid in LEAGUES and f["fixture"]["status"]["short"]=="FT":
            samples.setdefault(lid,str(f["fixture"]["id"]))
    print("Ligas con control", sorted(samples))
    if not samples:
        return
    control_detail(samples,"control-detalles")


def control_detail(samples, label):
    matches = query("B", "fixtures", label, ids="-".join(samples.values()))
    if not matches:
        return
    summary(matches)


def summary(matches):
    filled, missing = Counter(), Counter()
    events, nulls = Counter(), Counter()
    for match in matches:
        vals = [x for t in match.get("statistics",[]) for x in t["statistics"]]
        for v in vals:
            (missing if v["value"] is None else filled)[v["type"]]+=1
        for e in match.get("events",[]):
            events[e["type"]]+=1
            for k, path in {"minuto":("time","elapsed"),"extra":("time","extra"),
                            "equipo":("team","id"),"jugador":("player","id"),
                            "asistente":("assist","id")}.items():
                nulls[k]+=(e.get(path[0]) or {}).get(path[1]) is None
            for k in ("detail","comments"):
                nulls[k]+=e.get(k) is None
        print(match["league"]["id"],len(vals),len(match.get("events",[])),
              sorted(v["type"] for v in vals if v["value"] is None))
    print("Presentes",filled,"Nulos",missing,"Eventos",events,"Vacíos",nulls)


def extra():
    # Si queda presupuesto, contrastar Dinamarca y dos mercados adicionales.
    def budget():
        rows = [json.loads(l) for l in LOG.read_text().splitlines()]
        return 30-sum({r["label"]:r["cost"] for r in rows if r["src"]=="A"}.values())

    if budget() >= 2:
        dk = query("A","sports/soccer_denmark_superliga/odds","dinamarca-uk",
                   regions="uk", markets="h2h,totals")
        print("Dinamarca UK",len(dk))
    if budget()<2:
        return
    path = "sports/soccer_epl/events"
    rows = query("A",path,"calendario-epl")
    games = sorted(r["commence_time"] for r in rows if datetime.fromisoformat(r["commence_time"]) > datetime.now(timezone.utc))
    if not games:
        return
    eid = next(r["id"] for r in rows if r["commence_time"]==games[0])
    probe = query("A",path+"/"+eid+"/odds","totales-uk",regions="uk",
                  markets="alternate_totals_corners,alternate_totals_cards")
    for kind in ("corners","cards"):
        books = [b["key"] for b in probe.get("bookmakers",[]) if any(
            m["key"]=="alternate_totals_"+kind and any(
                {"Over","Under"} <= {x["name"] for x in m["outcomes"]
                                     if x.get("point")==y.get("point") and x.get("price",0)>1}
                for y in m["outcomes"]) for m in b["markets"])]
        print(kind, sorted(books))
    for region in ("us_ex","us_dfs","eu"):
        if budget()<1:
            break
        sample = query("A",path+"/"+eid+"/markets","extra-"+region,regions=region)
        books=sample.get("bookmakers",[])
        print(region,sorted(b["key"] for b in books), sorted({m["key"] for b in books
              for m in b["markets"] if "card" in m["key"] or "corner" in m["key"]}))


def by_season():
    for year in (2026, 2024):
        rows = query("B", "fixtures", "liga-"+str(year),league=140,season=year)
        print("Acceso",year, None if rows is None else len(rows))
        if rows and year==2024:
            control_detail({140:str(f["fixture"]["id"]) for f in rows
                             if f["fixture"]["status"]["short"]=="FT"}, "control-esp")


def single():
    rows = query("B", "fixtures","control-premier",league=39,season=2024)
    if not rows:
        return
    f = min((r["fixture"] for r in rows if r["fixture"]["status"]["short"]=="FT"),
            key=lambda x:x["timestamp"])
    for field in ("statistics","events"):
        sample = query("B", "fixtures/"+field,"control-"+field,fixture=f["id"])
        if sample is not None:
            summary([{"league":{"id":39},field:sample}])
    data = query("B","fixtures","control-id",id=f["id"])
    if data:
        summary(data)


def last_check():
    calendar = query("A","sports/soccer_denmark_superliga/events","calendario-dk")
    print("Dinamarca en calendario",len(calendar))
    games = query("B","fixtures","directo-final",live="all") or []
    current = [g for g in games if g["fixture"]["status"]["short"] in ("1H","2H","ET")]
    print("Jugando",len(current),"V2",sum(g["league"]["id"] in LEAGUES for g in current))
    if current:
        g = max(current,key=lambda x:x["league"]["id"] in LEAGUES)
        for field in ("statistics","events"):
            sample = query("B","fixtures/"+field,"vivo-"+field,fixture=g["fixture"]["id"])
            if sample is not None:
                summary([{"league":{"id":g["league"]["id"]},field:sample}])


def totals():
    rows = [json.loads(l) for l in LOG.read_text().splitlines()]
    for source in ("A","B"):
        calls = {r["label"]:r for r in rows if r["src"]==source}
        print(source,len(calls),sum(r["cost"] for r in calls.values()),
              [(r["label"],r["cost"]) for r in calls.values()])



def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    commands = {"claves": check, "ligas": coverage, "vivo": live_test,
                "precios": lambda: markets(odds()), "control": control,
                "extras": extra, "temporadas": by_season, "campos": single,
                "final": last_check, "consumo": totals}
    parser.add_argument("consulta", choices=commands)
    action = parser.parse_args().consulta
    LOG.parent.mkdir(exist_ok=True, parents=True)
    # La exclusión mutua protege la reserva de créditos en invocaciones simultáneas.
    lock = LOG.with_suffix(".lock")
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise SystemExit("Hay una verificación abierta") from None
    try:
        commands[action]()
    finally:
        lock.unlink()


if __name__ == "__main__":
    main()
