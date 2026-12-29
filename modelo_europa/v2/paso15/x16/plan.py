"""Planificador puro de X16. Todas las horas son segundos UTC."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import unicodedata

from proveedor import NAMES, epoch, month

H = 3600
WINDOW = {"P": (12*H,36*H), "C": (120,600)}
MARKETS = ("h2h","totals")


def clean(name):
    return "".join(c for c in unicodedata.normalize("NFKD", name.casefold().replace("ı","i")
                   .replace("ø","o").replace("æ","ae")) if c.isalnum())


# Grupos de equivalencias explícitos. Sin búsqueda por similitud.
GROUPS = {
    "ENG": """Brighton=Brighton and Hove Albion|Coventry=Coventry City|Hull=Hull City|
    Ipswich=Ipswich Town|Leeds=Leeds United|Man City=Manchester City|Man Utd=Manchester United|
    Newcastle=Newcastle United|Nott'm Forest=Nottingham Forest|Spurs=Tottenham Hotspur""",
    "ESP": """Deportivo Alaves=Alaves|Athletic Club=Athletic Bilbao|Atletico de Madrid=Atletico Madrid|
    FC Barcelona=Barcelona|Celta=Celta Vigo|RC Deportivo=Deportivo La Coruna|
    RCD Espanyol de Barcelona=Espanyol|Getafe CF=Getafe|Levante UD=Levante|Malaga CF=Malaga|
    R. Racing Club=Real Racing Club de Santander|Sevilla FC=Sevilla|Valencia CF=Valencia|Villarreal CF=Villarreal""",
    "ITA": "Milan=AC Milan|Roma=AS Roma|Atalanta=Atalanta BC|Internazionale=Inter Milan",
    "GER": """FC Augsburg=Augsburg|Bayer 04 Leverkusen=Bayer Leverkusen|FC Bayern Munchen=Bayern Munich|
    SV 07 Elversberg=Elversberg|1. FSV Mainz 05=FSV Mainz 05|SC Paderborn 07=SC Paderborn|
    1. FC Union Berlin=Union Berlin|SV Werder Bremen=Werder Bremen""",
    "FRA": """Angers SCO=Angers|AJ Auxerre=Auxerre|Stade Brestois 29=Brest|Havre Athletic Club=Le Havre|
    LOSC Lille=Lille|FC Lorient=Lorient|Olympique Lyonnais=Lyon|Olympique de Marseille=Marseille|
    OGC Nice=Nice|Stade Rennais FC=Rennes|RC Strasbourg Alsace=Strasbourg|Toulouse FC=Toulouse|ESTAC Troyes=Troyes""",
    "NED": """AZ=AZ Alkmaar|Excelsior Rotterdam=Excelsior|FC Twente=FC Twente Enschede|
    PEC Zwolle=FC Zwolle|FC Groningen=Groningen|sc Heerenveen=Heerenveen|PSV=PSV Eindhoven|Telstar=SC Telstar""",
    "POR": """Academico=Academico de Viseu|FC Alverca=Alverca|SL Benfica=Benfica|Maritimo M.=CS Maritimo|
    Casa Pia AC=Casa Pia|Estoril Praia=Estoril|FC Famalicao=Famalicao|Sporting CP=Sporting Lisbon|
    FC Arouca=Arouca|FC Porto=Porto|SC Braga=Braga|CD Nacional=Nacional|Gil Vicente FC=Gil Vicente""",
    "BEL": """Club Brugge=Club Brugge KV|Antwerp=Royal Antwerp|Waasland-Beveren=SK Beveren|
    Union St.-Gilloise=Union Saint-Gilloise|KVC Westerlo=Westerlo|Racing Genk=Genk|KAA Gent=Gent|
    Cercle Brugge KSV=Cercle Brugge|Royal Charleroi SC=Charleroi""",
    "TUR": """Amedspor=Amed SK|Istanbul Basaksehir=Basaksehir|Besiktas=Besiktas JK|Erzurumspor=Erzurum BB|
    Gaziantep=Gazisehir Gaziantep|Genclerbirligi=Genclerbirligi SK|Kasimpasa=Kasimpasa SK|
    Konyaspor=Torku Konyaspor|Corum=Corum FK""",
    "DEN": """Brondby=Brondby IF|Lyngby=Lyngby Boldklub|Nordsjaelland=FC Nordsjaelland|
    Silkeborg=Silkeborg IF|Sonderjyske=Sonderjyske Fodbold|Viborg=Viborg FF|FC Kobenhavn=FC Copenhagen"""
}
ALIASES = {(lg,clean(item)):clean(group.split("=")[0]) for lg,groups in GROUPS.items()
           for group in groups.split("|") for item in group.split("=")}


def club(lg, name):
    return ALIASES.get((lg,clean(name)),clean(name))


@dataclass(frozen=True, order=True)
class Game:
    start: int
    lg: str
    home: str
    away: str

    @property
    def key(self):
        return f"2627/{self.lg}/{self.home}/{self.away}/{self.start}"


def game(lg, home, away, utc):
    return Game(epoch(utc),lg,club(lg,home),club(lg,away))


def calendar(private):
    batches = sorted(p for p in (private/"jornadas").glob("20*") if (p/"actualizacion.json").is_file())
    rows = json.loads((batches[-1]/"calendario.json").read_bytes())
    lookup = {name:key for key,name in NAMES.items()}
    games, invalid = {}, Counter()
    for name, date, round_no, home, away, utc in rows:
        if name not in lookup:
            continue
        try:
            g = game(lookup[name], home, away, utc)
            if not ("2026-07" <= month(g.start) <= "2027-06") or g.home==g.away:
                raise ValueError()
        except (ValueError,TypeError,AttributeError):
            invalid[name]+=1
            continue
        games.setdefault(g,(name,date,round_no,home,away))
    if {g.lg for g in games} != set(NAMES):
        raise ValueError("calendario incompleto")
    return games,invalid


def event_game(lg, row):
    return game(lg,row["home_team"],row["away_team"],row["commence_time"])


def slots(games):
    # Un cierre puede servir de previa a otro grupo de encuentros.
    by_league = defaultdict(set)
    for g in games:
        by_league[g.lg].add(g.start)
    result = {}
    for lg, starts in by_league.items():
        closes = [s-300 for s in sorted(starts)]
        pending = []
        for s in sorted(starts):
            reuse = [c for c in closes if 12*H<=s-c<=36*H]
            if reuse:
                result[lg,s] = min(reuse,key=lambda c:(abs(s-24*H-c),c))
            else:
                pending.append(s)
        while pending:
            first = pending[0]
            group = [s for s in pending if s<=first+24*H]
            for s in group:
                result[lg,s] = max(first-24*H,group[-1]-36*H)
            pending = pending[len(group):]
    return {g:{"P":result[g.lg,g.start],"C":g.start-300} for g in sorted(games)}


def distribute(weights, budget):
    if not weights:
        return {}
    total = sum(weights.values())
    quota = {k:budget*v//total for k,v in weights.items()}
    left = budget-sum(quota.values())
    for k in sorted(weights,key=lambda k:(-(budget*weights[k]%total), k))[:left]:
        quota[k]+=1
    return quota


def plan(games, now, limits, done):
    # done contiene capturas o ventanas ya cerradas para la versión de inicio vigente.
    # Una celda (liga, instante, mercado) se paga una sola vez.
    groups = defaultdict(list)
    for g,pair in slots(games).items():
        if g.start-now < 120:
            continue
        for market in MARKETS:
            missing = tuple((s,t) for s,t in pair.items() if (g.key,s,market) not in done
                            and g.start-now >= WINDOW[s][0])
            if not missing:
                continue
            paired = (g.key,"P",market) in done
            if market=="totals" and len(missing)==1 and not paired:
                continue
            groups[g.lg,market,paired,missing].append(g)
    left = defaultdict(lambda:450,limits)
    selected = set()
    jobs = defaultdict(set)

    def need(k):
        lg,m,_,series = k
        return {(lg,max(t,now),market) for _,t in series
                for market in (MARKETS if m=="totals" else ("h2h",))} - selected

    def choose(k, quota=None):
        extra = need(k)
        costs = Counter(month(t) for _,t,_ in extra)
        if any(left[mo]<v for mo,v in costs.items()):
            return False
        if quota is not None and len(extra)>quota[k[0]]:
            return False
        for mo,v in costs.items():
            left[mo]-=v
        if quota is not None:
            quota[k[0]]-=len(extra)
        selected.update(extra)
        for s,t in k[3]:
            for g in groups[k]:
                jobs[g.lg,max(t,now)].add((g,s,k[1]))
        return True

    # Proteger antes que nada los cierres comprometidos en ambos mercados.
    for k in sorted(groups,key=lambda k:(k[3][-1][1],k[1],k[0])):
        if k[2]:
            choose(k)
    for market in MARKETS:
        buckets = defaultdict(list)
        for k in groups:
            if k[1]==market and not k[2]:
                buckets[month(max(now,k[3][-1][1]))].append(k)
        for mo,keys in sorted(buckets.items()):
            weights = Counter()
            for k in keys:
                weights[k[0]]+=len(groups[k])
            quota = distribute(weights,left[mo])
            def rank(k):
                cost = len(need(k))
                return (0 if not cost else 1, -len(groups[k])/max(1,cost),groups[k][0])
            active = set(keys)
            # Primera vuelta por liga. Después, reparto proporcional y sobrantes.
            for lg in sorted(weights):
                candidates = [k for k in keys if k[0]==lg]
                if candidates:
                    k = min(candidates,key=rank)
                    if choose(k):
                        quota[lg]=max(0,quota[lg]-len(k[3]))
                        active.remove(k)
            for q in (quota,None):
                # Solo hay que recalcular el beneficio marginal dentro de la misma liga.
                while active:
                    eligible = [k for k in active if q is None or len(need(k))<=q[k[0]]]
                    if not eligible:
                        break
                    k=min(eligible,key=rank)
                    active.remove(k)
                    choose(k,q)
    return jobs
