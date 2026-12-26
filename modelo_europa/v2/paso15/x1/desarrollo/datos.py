"""Lectores exclusivos de desarrollo. Filtrar cada temporada antes de proyectar estadísticas."""
from collections import defaultdict
import csv
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import re

from .calendario import CACHE
if '.' in __package__:
    from .. import fuentes as src
else:
    import fuentes as src

YEARS = (2023, 2024)
METRICS = dict(remates='S', arco='ST', corners='C', faltas='F', amarillas='Y', expulsiones='R')
CONFLICTS = {('B1','2024-09-29','Antwerp','Beerschot VA'),
             ('D1','2024-12-14','Union Berlin','Bochum')}
NAMES = {
 'ENG': ('Arsenal FC|Aston Villa FC|Brighton & Hove Albion|Chelsea FC|Liverpool FC|Manchester City FC|Manchester United|Manchester United FC|Newcastle United FC|Tottenham Hotspur|West Ham United',
         'Arsenal|Aston Villa|Brighton|Chelsea|Liverpool|Man City|Man United|Man United|Newcastle|Tottenham|West Ham'),
 'ESP': ('Athletic Club|Club Atlético de Madrid|FC Barcelona|Girona FC|Real Betis|Real Madrid CF|Real Sociedad|Real Sociedad de Fútbol|Sevilla FC|Villarreal CF',
         'Ath Bilbao|Ath Madrid|Barcelona|Girona|Betis|Real Madrid|Sociedad|Sociedad|Sevilla|Villarreal'),
 'ITA': ('AC Milan|ACF Fiorentina|AS Roma|Atalanta BC|Bologna FC 1909|FC Internazionale Milano|Juventus FC|Lazio Roma|SS Lazio|SSC Napoli',
         'Milan|Fiorentina|Roma|Atalanta|Bologna|Inter|Juventus|Lazio|Lazio|Napoli'),
 'GER': ('1. FC Heidenheim 1846|1. FC Union Berlin|1899 Hoffenheim|Bayer 04 Leverkusen|Bayer Leverkusen|Borussia Dortmund|Eintracht Frankfurt|FC Bayern München|SC Freiburg|VfB Stuttgart',
         'Heidenheim|Union Berlin|Hoffenheim|Leverkusen|Leverkusen|Dortmund|Ein Frankfurt|Bayern Munich|Freiburg|Stuttgart'),
 'FRA': ('AS Monaco FC|Lille OSC|OGC Nice|Olympique Lyonnais|Olympique Marseille|Paris Saint-Germain FC|RC Lens|Racing Club de Lens|Stade Brestois 29|Stade Rennais|Toulouse FC',
         'Monaco|Lille|Nice|Lyon|Marseille|Paris SG|Lens|Lens|Brest|Rennes|Toulouse'),
 'NED': ('AFC Ajax|FC Twente|Feyenoord Rotterdam|PSV','Ajax|Twente|Feyenoord|PSV Eindhoven'),
 'POR': ('FC Porto|SL Benfica|Sport Lisboa e Benfica|Sporting Braga|Sporting CP|Sporting Clube de Braga|Sporting Clube de Portugal|Vitória Guimarães',
         'Porto|Benfica|Benfica|Sp Braga|Sp Lisbon|Sp Braga|Sp Lisbon|Guimaraes'),
 'BEL': ('Club Brugge KV|KAA Gent|KRC Genk|RSC Anderlecht|Royal Antwerp FC|Union Saint-Gilloise',
         'Club Brugge|Gent|Genk|Anderlecht|Antwerp|St. Gilloise'),
 'TUR': ('Beşiktaş|Fenerbahçe|Galatasaray SK|İstanbul Başakşehir','Besiktas|Fenerbahce|Galatasaray|Buyuksehyr'),
 'DEN': ('FC København|FC Midtjylland|FC Nordsjælland','FC Copenhagen|Midtjylland|Nordsjaelland')
}
LOOKUP = {c:dict(zip(a.split('|'),b.split('|'),strict=True)) for c,(a,b) in NAMES.items()}


def check_year(y):
    if y not in YEARS:
        raise ValueError('Temporada cerrada')
    return y


def filtered(path, column, allowed, fields):
    """Los ficheros compartidos pasan primero por una lista positiva de temporadas."""
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader = csv.reader(f)
        head = next(reader)
        i = head.index(column)
        idx = {k:head.index(k) for k in fields}
        for row in reader:
            if row and row[i] in allowed:
                yield {k:row[j].strip() for k,j in idx.items()}


def domestic():
    found, rows = set(), []
    for y in YEARS:
        for code,label in src.FD.items():
            folder = src.DATA/'footballdata'
            dk = code == 'DEN'
            fields = ['Date','Home','Away','HG','AG','Res'] if dk else [
                'Date','HomeTeam','AwayTeam','FTHG','FTAG','FTR','Div',
                *(s+k for s in 'HA' for k in METRICS.values())]
            it = (filtered(folder/'DNK.csv','Season',{f'{y}/{y+1}'},fields) if dk else
                  src.columns(folder/f'{y%100}{y%100+1}'/f'{label}.csv',fields))
            for row in it:
                day = datetime.strptime(row['Date'],'%d/%m/%Y').date()
                if not date(y,7,1)<=day<date(y+1,7,1) or row.get('Div',label)!=label:
                    raise ValueError('Fecha o liga fuera de desarrollo')
                h,a,gh,ga,sign = [row[k] for k in fields[1:6]]
                key = label,day.isoformat(),h,a
                if key in CONFLICTS:
                    found.add(key)
                    continue
                score = int(gh),int(ga)
                if sign != ('H' if score[0]>score[1] else 'A' if score[0]<score[1] else 'D'):
                    raise ValueError('Marcador contradictorio')
                actual = {'goles':score}
                for k,col in METRICS.items():
                    if all(row.get(s+col,'').isdigit() for s in 'HA'):
                        actual[k] = tuple(int(row[s+col]) for s in 'HA')
                rows.append(dict(y=y,lg=code,day=day,teams=(h,a),actual=actual))
    rows.sort(key=lambda g:(g['day'],g['lg'],g['teams']))
    if found!=CONFLICTS or [sum(g['y']==y for g in rows) for y in YEARS]!=[3249,3208]:
        raise ValueError('Revisar el corte de liga')
    if len({(g['lg'],g['day'],t) for g in rows for t in g['teams']})!=2*len(rows):
        raise ValueError('Más de un partido por club y día')
    return rows


def chances(rows):
    leagues, names = src.mappings()
    aliases = json.loads((src.STEP/'historicos/alias.json').read_text(encoding='utf8'))
    index = defaultdict(set)
    cols = 'country league season_year match_date home_team away_team home_score away_score possession_home possession_away xg_home xg_away shots_total_home shots_total_away'.split()
    for r in filtered(src.V/'fuentes/xgmind.csv','season_year',{'2023','2024'},cols):
        code = leagues.get((r['country'],r['league']))
        if code not in src.CODES:
            continue
        teams = tuple(src.norm(names[code].get(r[k],r[k])) for k in ('home_team','away_team'))
        index[int(r['season_year']),code,r['match_date'],teams].add(tuple(r[k] for k in cols[6:]))
    for g in rows:
        code = g['lg']
        teams = tuple(aliases[src.FD[code]].get(t,src.norm(t)) for t in g['teams'])
        found = index.get((g['y'],code,g['day'].isoformat(),teams))
        if not found or len(found)!=1:
            continue
        pairs = next(iter(found))
        if tuple(map(float,pairs[:2])) != g['actual']['goles']:
            continue
        if src.fraction(*pairs[2:4]):
            g['actual']['posesion'] = tuple(map(float,pairs[2:4]))
        try:
            vals = tuple(map(float,pairs[4:]))
        except ValueError:
            continue
        if all(0<=n<100 for n in vals) and src.countable(vals[2:]):
            g['chance'] = vals


def in_window(day,played):
    return 1 <= (day-played).days <= 14


def european(rows):
    """Solo identidad y fecha. Validar todos los cruces antes de aceptar ausencias."""
    teams = {(g['y'],g['lg'],t) for g in rows for t in g['teams']}
    days, audit = defaultdict(set),{}
    for y,expected in zip(YEARS,[(125,141,141),(189,189,153)],strict=True):
        for comp,n in zip(('cl','el','conf'),expected,strict=True):
            year = check_year(y)
            p = CACHE/f'{year}-{year%100+1}-{comp}.txt'
            raw = p.read_bytes()
            fixtures, day, count = set(),None,0
            for line in raw.decode('utf-8-sig').splitlines():
                md = re.match(r'^  (\w{3}) (\w{3}) (\d+)(?: (\d{4}))?\s*$',line)
                if md:
                    month = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split().index(md[2])+1
                    day = date(y+int(month<7),month,int(md[3]))
                    if day.weekday()!='Mon Tue Wed Thu Fri Sat Sun'.split().index(md[1]):
                        raise ValueError('Día inconsistente')
                if ' v ' not in line:
                    continue
                m = re.match(r'^\s*(?:\d\d:\d\d\s+)?(.+?) \(([A-Z]{3})\) +v +(.+?) \(([A-Z]{3})\)',line)
                if not m or not day:
                    raise ValueError('Falta fecha o identidad')
                fixtures.add((day,m[1],m[3]))
                for name,lg in ((m[1],m[2]),(m[3],m[4])):
                    lg = 'FRA' if lg=='MCO' else lg
                    if lg not in src.CODES:
                        continue
                    key = (y,lg,LOOKUP[lg].get(name,name))
                    if key not in teams or day in days[key]:
                        raise ValueError(f'Identidad europea sin resolver en {p.name}: {key}')
                    days[key].add(day)
                    count+=1
            if len(fixtures)!=n:
                raise ValueError('Calendario europeo incompleto')
            audit[p.name] = dict(partidos=n,participaciones=count,sha256=hashlib.sha256(raw).hexdigest())
    for g in rows:
        g['carga'] = tuple(sum(in_window(g['day'],s) for s in days[g['y'],g['lg'],t])
                           for t in g['teams'])
    return audit
