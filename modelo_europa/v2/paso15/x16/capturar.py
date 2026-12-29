"""Capturas X16. No importa ni escribe en el motor de predicciones."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import json
import math
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan import Game, MARKETS, NAMES, WINDOW, calendar, event_game, plan
from proveedor import (Client, SPORT, Stop, Temporary, balance, connect, epoch,
                       key_from, log, month, stamp)

EXCHANGES = {"betfair_ex_eu","matchbook","smarkets"}


@contextmanager
def exclusive(folder):
    import os
    with (folder/"proceso.lock").open("a+b") as handle:
        handle.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            raise Stop("ocupado") from None
        yield


def init(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS sample(
        game TEXT, phase TEXT, market TEXT, kickoff INTEGER, event TEXT, call INTEGER,
        received REAL, status TEXT, prices TEXT, reasons TEXT, v2time TEXT,
        PRIMARY KEY(game,phase,market));
    CREATE TABLE IF NOT EXISTS schedule(
        game TEXT PRIMARY KEY, league TEXT, kickoff INTEGER, seen REAL);
    CREATE TABLE IF NOT EXISTS change_log(
        game TEXT, seen REAL, active INTEGER, PRIMARY KEY(game,seen));
    CREATE TABLE IF NOT EXISTS attempts(
        game TEXT, phase TEXT, market TEXT, call INTEGER,
        PRIMARY KEY(game,phase,market,call));
    """)
    for t in ("sample","api","receipt","journal","schedule","attempts","change_log"):
        for op in ("DELETE","UPDATE"):
            db.execute(f"""CREATE TRIGGER IF NOT EXISTS immutable_{t}_{op}
                       BEFORE {op} ON {t} BEGIN SELECT RAISE(ABORT,'solo agregar'); END""")


def track(db,games,now):
    known = {r[0]:r[1] for r in db.execute("SELECT game,active FROM change_log ORDER BY seen")}
    live = {g.key for g in games}
    with db:
        for g in games:
            if g.key not in known:
                db.execute("INSERT INTO schedule VALUES (?,?,?,?)",(g.key,g.lg,g.start,now))
            if not known.get(g.key,False):
                db.execute("INSERT INTO change_log VALUES (?,?,1)",(g.key,now))
        for key, active in known.items():
            if active and key not in live and int(key.rsplit("/",1)[1])>now:
                db.execute("INSERT INTO change_log VALUES (?,?,0)",(key,now))


def emissions(private, games):
    # Solo la hora asociada al mismo partido y versión de inicio.
    index = {tuple(v):g for g,v in games.items()}
    out = {}
    for p in [private/"registro.jsonl",*sorted((private/"jornadas").glob("*/eventos.jsonl"))]:
        if not p.exists():
            continue
        with p.open("rb") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                    if row.get("tipo")!="base" or not row.get("V2"):
                        continue
                    g = index.get(tuple(row["partido"]))
                    if g and epoch(row["inicio"])==g.start and epoch(row["emitido"])<g.start:
                        out.setdefault(g.key,row["emitido"])
                except (ValueError,KeyError,TypeError,AttributeError):
                    continue
    return out


def allowed(g,phase,received):
    lo,hi = WINDOW[phase]
    return lo<=g.start-received<=hi


def matches(lg,rows):
    by_game = defaultdict(list)
    ids = Counter()
    for row in rows:
        if row.get("sport_key")!="soccer_"+SPORT[lg] or not row.get("id"):
            continue
        ids[row["id"]]+=1
        by_game[event_game(lg,row)].append(row)
    return {g:rs[0] for g,rs in by_game.items() if len(rs)==1 and ids[rs[0]["id"]]==1}


def extract(event, market, phase, received):
    prices, reasons = {},Counter()
    labels = ([event["home_team"],"Draw",event["away_team"]] if market=="h2h"
              else ["Over","Under"])
    for b in event.get("bookmakers",[]):
        book = b["key"]
        options = [m for m in b["markets"] if m["key"]==market]
        if len(options)!=1:
            reasons["sin_mercado"]+=1
            continue
        m = options[0]
        try:
            when = epoch(m.get("last_update"))
        except (TypeError,ValueError,AttributeError):
            reasons["sin_hora"]+=1
            continue
        if not 0 <= received-when <= (180 if phase=="C" else 600):
            reasons["hora_invalida"]+=1
            continue
        outcomes = [o for o in m["outcomes"] if market=="h2h" or o.get("point")==2.5]
        values = {o["name"]:o.get("price") for o in outcomes}
        if (len(outcomes)!=len(labels) or set(values)!=set(labels)
                or not all(isinstance(p,(float,int)) and math.isfinite(p) and p>1 for p in values.values())):
            reasons["linea_incompleta"]+=1
            continue
        prices[book] = {"odds":[values[k] for k in labels],"utc":m["last_update"],
                        "exchange":book in EXCHANGES or "_ex_" in book}
    return prices,reasons


def consensus(prices, permitted=None):
    probs = []
    for k,b in prices.items():
        if b["exchange"] or (permitted is not None and k not in permitted):
            continue
        inv = [1/o for o in b["odds"]]
        probs.append([x/sum(inv) for x in inv])
    if len(probs)<3:
        return None
    med = [statistics.median(col) for col in zip(*probs)]
    return [x/sum(med) for x in med]


def save(db,entries,events,call,received,v2,why=None):
    count = Counter()
    with db:
        for g,s,m in sorted(entries):
            if not allowed(g,s,received):
                count["fuera_ventana"]+=1
                continue
            row = events.get(g)
            prices,reasons = extract(row,m,s,received) if row else ({},{})
            status = ("valida" if prices else "sin_precio") if row else (why or "sin_evento")
            body = dict(books=prices,consensus=consensus(prices),line=2.5 if m=="totals" else None)
            result = db.execute("INSERT OR IGNORE INTO sample VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (g.key,s,m,g.start,row["id"] if row else None,call,received,status,
                         json.dumps(body,allow_nan=False),json.dumps(reasons),v2.get(g.key)))
            if result.rowcount:
                count[status]+=1
    return dict(count)


def paired(pre,close):
    if not pre["event"] or pre["event"]!=close["event"] or pre["game"]!=close["game"]:
        return None
    if pre["market"]!=close["market"] or not pre["received"]<close["received"]<close["kickoff"]:
        return None
    a,b = (json.loads(r["prices"])["books"] for r in (pre,close))
    common = {k for k in a.keys()&b.keys() if not a[k]["exchange"] and not b[k]["exchange"]}
    if len(common)<3:
        return None
    return consensus(a,common),consensus(b,common)


def batch(api,lg,entries,v2):
    db = api.db
    attempts = Counter(tuple(r) for r in db.execute("SELECT game,phase,market FROM attempts"))
    def tries(x):
        return attempts[(x[0].key,x[1],x[2])]
    entries = {x for x in entries if tries(x)<2}
    if not entries:
        return
    # Verificación de identidad y saldo inmediatamente anterior a cada lectura.
    ev_call,checked,rows = api.query(lg)
    verified = matches(lg,rows)
    entries = {x for x in entries if allowed(x[0],x[1],checked)}
    missing = {x for x in entries if x[0] not in verified}
    if missing:
        save(db,missing,{},ev_call,checked,v2,"sin_cruce_exacto")
    good = entries-missing
    if not good:
        return
    if max(tries(x) for x in good)>0:
        # Un fallo de red no permite un tercer envío aunque la PC se reinicie.
        retry = True
    else:
        retry = False
    start = time.time()
    good = {x for x in good if allowed(x[0],x[1],start)}
    if not good:
        return
    ids = {verified[g]["id"] for g,s,m in good}
    totals = any(m=="totals" for g,s,m in good)
    previous = db.execute("SELECT max(id) FROM api").fetchone()[0]
    try:
        call,received,rows = api.query(lg,ids,totals,retry)
    except Temporary:
        call = db.execute("SELECT max(id) FROM api WHERE id>?",(previous,)).fetchone()[0]
        with db:
            db.executemany("INSERT INTO attempts VALUES (?,?,?,?)",
                           [(g.key,s,m,call) for g,s,m in good])
        if retry:
            save(db,good,{},call,time.time(),v2,"fallo_transitorio")
        raise
    by_game = {g:r for g,r in matches(lg,rows).items() if g in verified and r["id"]==verified[g]["id"]}
    result = save(db,good,by_game,call,received,v2)
    log(db,"captura",league=lg,call=call,counts=result)
    print(lg,result)

def summary(db, now):
    stats = defaultdict(Counter)
    latest = dict(db.execute("SELECT game,active FROM change_log ORDER BY seen"))
    samples = {(r["game"],r["phase"],r["market"]):r for r in db.execute("SELECT * FROM sample")}
    coverage = Counter()
    for game,lg,kick,seen in db.execute("SELECT * FROM schedule"):
        if not latest[game]:
            continue
        for m in MARKETS:
            a = stats[month(kick),lg,m]
            if seen>=kick:
                a["anteriores_al_inicio_del_estudio"]+=1
                continue
            a["programados"]+=1
            a["inicios_con_hora_superada"]+=int(now>=kick)
            for phase in WINDOW:
                row = samples.get((game,phase,m))
                if row:
                    a["prevista_"+phase]+=1
                    a[phase+"_"+row["status"]]+=1
                    if row["status"]=="valida":
                        body = json.loads(row["prices"])
                        a["casas_"+phase]+=sum(not b["exchange"] for b in body["books"].values())
                        a["segundos_antes_"+phase]+=round(kick-row["received"])
                        for book in body["books"].values():
                            a["edad_max_seg_"+phase]=max(a["edad_max_seg_"+phase],
                                                        round(row["received"]-epoch(book["utc"])))
                        for reason,n in json.loads(row["reasons"]).items():
                            a["descartes_"+phase+"_"+reason]+=n
                        a["consenso_"+phase]+=int(bool(body["consensus"]))
                        a["pinnacle_"+phase]+=int("pinnacle" in body["books"])
                        if phase=="P" and row["v2time"]:
                            delay = row["received"]-epoch(row["v2time"])
                            a["desfase_abs_seg_V2"]+=round(abs(delay))
                            a["con_V2"]+=1
                            a["simultanea"]+=int(abs(delay)<=300)
                            a["posterior_V2"]+=int(delay>0)
                elif kick-now<WINDOW[phase][0]:
                    a["sin_lectura_"+phase]+=1
            p,c = (samples.get((game,s,m)) for s in WINDOW)
            if p and c and paired(p,c):
                a["pares_comparables"]+=1
                coverage[lg]+=1
    result = {" ".join(k):dict(v) for k,v in sorted(stats.items())}
    for lg,spent in db.execute("""SELECT league,sum(coalesce(spent,reserved))
                                FROM api LEFT JOIN receipt ON api.id=receipt.call GROUP BY league"""):
        result["consumo "+lg]={"creditos":spent,"pares":coverage[lg],
                               "por_par":spent/coverage[lg] if coverage[lg] else None}
    return result


def tick(private,db,api,preview=False):
    games,invalid = calendar(private)
    now = int(time.time())
    if not preview:
        track(db,games,now)
    cycle = month(now)
    today = stamp(now)[:10]
    visited = {r[0] for r in db.execute("""SELECT league FROM api
               WHERE purpose='events' AND sent>=?""",(epoch(today+"T00:00:00Z"),))}
    if not preview and not visited:
        api.query("ENG")
        visited.add("ENG")
    limits = {cycle:balance(db,cycle)[2]}
    done = {tuple(r) for r in db.execute("SELECT game,phase,market FROM sample")}
    jobs = plan(games,now,limits,done)
    due = [(lg,job) for (lg,at),job in jobs.items() if at<=now]
    costs = Counter()
    for (_,t),job in jobs.items():
        costs[month(t)]+=len({m for g,s,m in job})
    if preview:
        print("Presupuesto",balance(db,cycle),"Plan",dict(costs),"Inválidas",sum(invalid.values()))
        for (lg,t),job in sorted(jobs.items(),key=lambda row:row[0][1])[:6]:
            print(lg,stamp(t),len({g for g,s,m in job}),sorted({s for g,s,m in job}))
        return
    if due:
        v2 = emissions(private,games)
        failures = []
        for lg,job in sorted(due,key=lambda pair:min(g.start for g,s,m in pair[1])):
            try:
                batch(api,lg,job,v2)
            except Temporary:
                failures.append(lg)
                log(db,"transitorio",league=lg)
            time.sleep(.25)
        if failures:
            raise Temporary("transitorio")
    else:
        # Una comprobación de calendario por liga y día, repartida entre turnos.
        lg = next((key for key in SPORT if key not in visited),None)
        if lg:
            _,checked,rows = api.query(lg)
            valid = matches(lg,rows)
            log(db,"calendario",league=lg,events=len(rows),matched=len(valid.keys()&games.keys()))
    if due or len(visited)<10:
        log(db,"plan",jobs=len(jobs),credits=costs,invalid=invalid)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action",choices=("turno","plan","estado"))
    p.add_argument("--root",type=Path,required=True)
    args = p.parse_args()
    private = args.root.resolve()/"modelo_europa/v2/paso15/privado"
    base = private/"x16"
    base.mkdir(exist_ok=True)
    with exclusive(base):
        db = connect(base/"control.sqlite")
        init(db)
        try:
            if args.action=="estado":
                print("Normal, incidencias, disponibles",balance(db,month(time.time())))
                print(json.dumps(summary(db,time.time()),ensure_ascii=False,indent=2))
                return 0
            recent = db.execute("SELECT at,kind,info FROM journal WHERE kind IN ('pausa','error') ORDER BY id DESC LIMIT 1").fetchone()
            if args.action=="turno" and recent:
                if recent["kind"]=="pausa" and month(recent["at"])==month(time.time()):
                    return 2
                if recent["kind"]=="error" and time.time()-recent["at"]<50:
                    return 1
            api = Client(db,key_from(args.root)) if args.action=="turno" else None
            tick(private,db,api,args.action=="plan")
            return 0
        except Exception as exc:
            reason = str(exc) if isinstance(exc,(Stop,Temporary)) else type(exc).__name__
            log(db,"pausa" if reason in ("revisar_consumo","http_401","http_403","http_429") else "error",
                reason=reason)
            print("X16",reason)
            return 1
        finally:
            db.close()


if __name__=="__main__":
    sys.exit(main())
