"""Fuentes de solo lectura. Únicamente columnas de identidad, hechos deportivos y fechas."""
import ast
import csv
import hashlib
import io
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEP = HERE.parent
MOD = STEP.parents[1]
V = MOD/'v2'
DATA = MOD/'datos'
CURRENT = DATA/'openmatchday_2627'
FREEZE = '2026-12-22'
OUT = HERE/'entrega/fase0'
CODES = 'ENG ESP ITA GER FRA NED POR BEL TUR DEN'.split()
FD = dict(zip(CODES, 'E0 SP1 I1 D1 F1 N1 P1 B1 T1 DNK'.split()))
LEAGUE = dict(zip(CODES, ['Premier League','LaLiga','Serie A','Bundesliga','Ligue 1',
                           'Eredivisie','Primeira Liga','Bélgica','Süper Lig','Superliga']))
CODE = {v:k for k,v in LEAGUE.items()}
STATS = ['goles','remates','arco','corners','faltas','amarillas','expulsiones',
         'fueras','bloqueados','paradas','posesion','bandas']
FILES = {}


def blob(path):
    raw = path.read_bytes()
    label = path.relative_to(MOD).as_posix()
    if 'privado' in path.parts:
        label = 'Football-Data/2627/' + path.name
    FILES[label] = hashlib.sha256(raw).hexdigest()
    return raw


def read(path):
    return json.loads(blob(path))


def columns(path, names, delim=','):
    # Proyectar solo campos especificados. No pasar la fila del proveedor a la auditoría.
    raw = blob(path)
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = raw.decode('cp1252')
    data = csv.reader(io.StringIO(text), delimiter=delim)
    header = next(data)
    keys = {n:header.index(n) for n in names if n in header}
    if any(header.count(n) > 1 for n in keys):
        raise ValueError('Encabezado ambiguo')
    for row in data:
        if row:
            yield {n:row[i].strip() for n,i in keys.items() if i < len(row)}


def literal(path, name):
    # Extrae solo constantes de nombres, sin importar módulos del modelo.
    for node in ast.parse(blob(path).decode('utf-8-sig')).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == name:
            return node.value
    raise KeyError(name)


def norm(t):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', t.lower().replace('ı','i')))


def mappings():
    src = MOD/'fuentes_recientes.py'
    competitions = {name:code for code,name in ast.literal_eval(literal(src, 'LEAGUES')).items()}
    aliases = literal(src, 'ALIAS')
    result = {}
    for k, val in zip(aliases.keys, aliases.values):
        if not isinstance(val, ast.Call) or val.func.id != 'mapping':
            raise ValueError('Cambió un diccionario de clubes')
        a, b = [ast.literal_eval(s).split('|') for s in val.args]
        result[ast.literal_eval(k)] = dict(zip(a,b,strict=True))
    return competitions, result


def fraction(a, b):
    try:
        x, y = float(a), float(b)
        return 0 < x < 100 and 0 < y < 100 and abs(x+y-100) <= .15
    except (ValueError, TypeError):
        return False


def countable(values):
    return len(values) == 2 and all(isinstance(t,(float,int)) and not isinstance(t,bool)
                                    and math.isfinite(t) and t >= 0 and int(t) == t for t in values)


def possessions():
    leagues, names = mappings()
    index = defaultdict(set)
    fields = 'country league season_year match_date home_team away_team home_score away_score possession_home possession_away'
    for q in columns(V/'fuentes/xgmind.csv', fields.split()):
        code = leagues.get((q['country'],q['league']))
        if not code or q['season_year'] not in ('2023','2024','2025'):
            continue
        if not fraction(q.get('possession_home'),q.get('possession_away')):
            continue
        names2 = [norm(names[code].get(q[k],q[k])) for k in ('home_team','away_team')]
        goals = tuple(float(q[k]) for k in ('home_score','away_score'))
        index[code,q['match_date'],*names2].add((goals, q['possession_home'], q['possession_away']))
    return index


def fdrows(code, season, aliases):
    dk = code == 'DEN'
    label = FD[code]
    if season == 2026:
        # Copia anterior del fichero de liga. Solo fecha, equipos, goles y árbitro.
        path = STEP/'mercado_2627/privado'/f'{label}.csv'
    else:
        folder = DATA/'footballdata'
        path = folder/'DNK.csv' if dk else folder/f'{season%100}{season%100+1}/{label}.csv'
    ids = ('Home','Away','HG','AG','Res') if dk else ('HomeTeam','AwayTeam','FTHG','FTAG','FTR')
    names = ['Date','Div','Season','Referee',*ids]
    stats = dict(remates='S', arco='ST', faltas='F', corners='C', amarillas='Y', expulsiones='R')
    if season != 2026:
        names.extend(side+suffix for suffix in stats.values() for side in 'HA')
    for rec in columns(path,names):
        if dk and rec['Season'] != f'{season}/{season+1}':
            continue
        if not dk and rec['Div'] != label:
            raise ValueError('Código de liga inesperado')
        day = datetime.strptime(rec['Date'],'%d/%m/%Y').date().isoformat()
        if not f'{season}-07-01' <= day < f'{season+1}-07-01':
            raise ValueError('Fecha fuera de temporada')
        h,a,gh,ga,sign = (rec[k] for k in ids)
        teams = tuple(aliases[label].get(n,norm(n)) for n in (h,a))
        values = set()
        score = (int(gh),int(ga)) if gh.isdigit() and ga.isdigit() else None
        if score and sign == ('H' if score[0]>score[1] else 'A' if score[0]<score[1] else 'D'):
            values.add('goles')
        for k, suffix in stats.items():
            if all(rec.get(s+suffix,'').isdigit() for s in 'HA'):
                values.add(k)
        yield (code,day,*teams), score, values, bool(rec.get('Referee')), h, a


def history(aliases, audit):
    pos = possessions()
    conflicts = {(t['liga'],t['dia'],t['local'],t['visita']) for t in
                 columns(STEP/'historicos/revision.csv','liga dia local visita observacion'.split(),';')
                 if t['observacion']=='marcador distinto'}
    for yr in (2023,2024,2025):
        for code in CODES:
            for k, y, fields, ref, home, away in fdrows(code,yr,aliases):
                lg,day,h,a = k
                if (LEAGUE[code],day,home,away) in conflicts or 'goles' not in fields:
                    audit['historicos_descartados'] += 1
                    continue
                candidates = pos.get(k,set())
                if len(candidates)==1 and next(iter(candidates))[0]==y:
                    fields.add('posesion')
                yield dict(key=k, year=yr, week=None, fields=fields, ref=ref, xi=False,
                           reports=False, names=False, report_source=None)


def current(aliases, audit):
    tag = ast.literal_eval(literal(MOD/'actual.py','ALIAS'))
    rosters = defaultdict(lambda:defaultdict(list))
    officials = defaultdict(list)
    for code in CODES:
        if code != 'DEN':
            for k,score,fields,known,_,_ in fdrows(code,2026,aliases):
                if known and 'goles' in fields:
                    officials[k].append(score)
        path, = CURRENT.glob(code+'_1_*_players.csv')
        for q in columns(path,'home away date side starter player_id'.split()):
            if q['starter'] != '1':
                continue
            names = [tag.get(s,s) if code=='DEN' else s for s in (q['home'],q['away'])]
            rosters[code,q['date'],*names][q['side']].append(q['player_id'])
    supplements = {}
    for packet in read(CURRENT/'alineaciones.json').values():
        rec = packet['results'][0]
        code = packet['league']
        h,a = [tag.get(s,s) if code == 'DEN' else s for s in (rec['home'], rec['away'])]
        starters = defaultdict(list)
        for player in packet['players']:
            if str(player['starter']) == '1':
                starters[player['side']].append(player['player_id'])
        if (code,rec['date'],h,a) in supplements:
            raise ValueError('Acta complementaria ambigua')
        supplements[code,rec['date'],h,a] = (int(rec['ft_home']),int(rec['ft_away'])), starters
    available = {}
    for q in columns(V/'disponibilidad.csv','liga fecha_partido local visitante parte_local parte_visita fuente_bajas'.split(),';'):
        k = CODE[q['liga']],q['fecha_partido'],q['local'],q['visitante']
        if k in available:
            raise ValueError('Parte ambiguo')
        dates = [q[n] for n in ('parte_local','parte_visita')]
        ok = bool(q['fuente_bajas'] and q['fuente_bajas'] != 'ND') and all(s and s != 'ND' and 1 <= (date.fromisoformat(k[1])-date.fromisoformat(s)).days <= 10 for s in dates)
        available[k] = ok, q['fuente_bajas']
    named = set()
    p8 = V/'paso8/resultados'
    for q in columns(p8/'reemplazos.csv','partido liga jornada equipo jugador motivo fecha fuente'.split(),';'):
        if q['jugador'] and q['fuente'] and q['motivo'] and 1 <= (date.fromisoformat(q['partido'])-date.fromisoformat(q['fecha'])).days <= 10:
            named.add((q['liga'],q['partido'],int(q['jornada']),q['equipo']))
    auxiliary = {}
    for q in columns(p8/'posesion_y_saques.csv','liga fecha jornada local visita posesion_real_0 posesion_real_1 bandas_real_0 bandas_real_1'.split(),';'):
        k = CODE[q['liga']],q['fecha'],q['local'],q['visita']
        if k in auxiliary:
            raise ValueError('Auxiliar ambiguo')
        auxiliary[k] = q
    panel = read(MOD/'salida/temporada_2627.json')
    if panel['season'] != '2026/27':
        raise ValueError('Se requiere el corte 2026/27')
    for g in panel['games']+panel['historial']:
        if g.get('real') is None or g['fecha'] > FREEZE:
            continue
        lg, day, h, a, j = [g[n] for n in ('liga','fecha','local','visita','jornada')]
        k = CODE[lg],day,h,a
        key = CODE[lg],day,norm(h),norm(a)
        fields = set()
        for i, label in enumerate(STATS[:10]):
            if countable([side[i] for side in g['real']]):
                fields.add(label)
        if 'goles' not in fields:
            raise ValueError('Falta resultado')
        if any(v[1]==5 for v in (g.get('acta') or {}).get('differences',[])):
            fields.discard('amarillas')
            audit['amarillas_en_conflicto'] += 1
        aux = auxiliary.get(k)
        if aux and int(aux['jornada'])==j:
            if fraction(aux['posesion_real_0'],aux['posesion_real_1']):
                fields.add('posesion')
            if all(aux['bandas_real_'+s].isdigit() for s in '01'):
                fields.add('bandas')
        ok,source = available.get(k,(False,None))
        names = all((lg,day,j,t) in named for t in (h,a))
        roster = rosters.get(k,{})
        xi = all(len(roster.get(s,[]))==11 and all(roster[s]) and len(set(roster[s]))==11 for s in 'HA')
        if not xi and k in supplements:
            score, extra = supplements[k]
            if score == tuple(side[0] for side in g['real']):
                xi = all(len(extra[s])==11 and all(extra[s]) and len(set(extra[s]))==11 for s in 'HA')
                audit['xi_acta_complementaria'] += int(xi)
        ref = officials.get(key)==[tuple(side[0] for side in g['real'])]
        yield dict(key=key,year=2026,week=j,fields=fields,ref=ref,xi=xi,
                   reports=ok,names=names,report_source=source)


def observations():
    audit = Counter()
    aliases = read(STEP/'historicos/alias.json')
    rows = [*history(aliases,audit), *current(aliases,audit)]
    keys = [g['key'] for g in rows]
    if len(keys)!=len(set(keys)) or any(not h or not a or h==a for _,_,h,a in keys):
        raise ValueError('Identidades no únicas')
    return sorted(rows,key=lambda g:g['key'][1]),audit
