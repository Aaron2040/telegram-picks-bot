"""Convertir las dos fuentes por separado, sin leer cuotas de cierre."""
from collections import Counter, defaultdict
import csv
from datetime import datetime
import io
import json
import math
import re
import sys
import unicodedata
from zoneinfo import ZoneInfo

import numpy as np

from fuente import HERE, OM, FD, sha

M1 = HERE.parents[1]
STEP = M1.parent
sys.path.insert(0, str(STEP.parents[2]))
from modelo_europa.v2.paso15 import registro as r
from modelo_europa.v2.paso15.m1 import mercado, cobertura

PL = 'Premier League'
VERSION = 'M1-OM-2.0'
LOCK = M1/'entrega/fase1/congelado.json'
RHO = json.loads(LOCK.read_bytes())['rho']
if RHO != -.07:
    raise ValueError('Cambió rho')


def normal(s):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', s.lower().replace('ı', 'i')))


def probability(prices):
    if len(prices) < 2:
        return None
    q = np.median([mercado.sin_margen(p) for p in prices.values()], axis=0)
    return q/q.sum()


def model(one, total):
    p, q = probability(one), probability(total)
    if p is None or q is None:
        return None
    mu, grid, error = mercado.ajustar(1/p, 1/q, RHO)
    signs = [np.tril(grid, -1).sum(), grid.trace(), np.triu(grid, 1).sum()]
    top = [divmod(int(i), mercado.N) for i in np.argsort(-grid.ravel(), kind='stable')[:3]]
    return dict(version=VERSION, rho=RHO, terna_mercado=p.tolist(), total_mercado=q.tolist(),
                probabilidad=signs, medias=mu.tolist(), residuo=error, alto=error > .03,
                marcadores=[dict(local=h, visita=a, probabilidad=grid[h, a]) for h, a in top],
                matriz=grid.tolist())


def parse_csv(raw):
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = raw.decode('cp1252')
    data = csv.DictReader(io.StringIO(text))
    names = [k for k in data.fieldnames if k]
    if len(names) != len(set(names)):
        raise ValueError('Columnas duplicadas')
    return data


def groups(rows):
    by = defaultdict(lambda: defaultdict(set))
    exact = []
    for row in rows:
        if row['scope'] != 'full_time':
            continue
        house = ' '.join(row['bookmaker'].casefold().split())
        if not house:
            continue
        try:
            value = float(row['odds'])
        except (ValueError, TypeError):
            continue
        if not math.isfinite(value) or value <= 1:
            continue
        market, pick = row['market'], row['selection'].strip()
        if market == 'correct_score':
            exact.append(dict(casa=house, indice=row['selection_index'], etiqueta=pick, cuota=value))
        elif market == 'home_draw_away' and not row['line'].strip():
            by['1X2', house][pick].add(value)
        elif market == 'over_under' and re.fullmatch(r'2\.50*', row['line'].strip()):
            by['OU', house][pick].add(value)

    def complete(name, keys):
        return {book: [next(iter(t[k])) for k in keys] for (mk, book), t in by.items()
                if mk == name and all(len(t[k]) == 1 for k in keys)}

    return complete('1X2', ['home', 'draw', 'away']), complete('OU', ['over', 'under']), exact


def english(files, agenda, captured):
    offers = defaultdict(list)
    for row in parse_csv(files['odds_markets_2627.csv']):
        offers[row['match_id'], row['event_id']].append(row)
    fixtures = list(parse_csv(files['odds_fixtures_2627.csv']))
    keys = [(PL, x['date'], int(x['gw']), x['home'].strip(), x['away'].strip()) for x in fixtures]
    counts = Counter(keys)
    ids = Counter((x['match_id'], x['event_id']) for x in fixtures)
    for k, x in zip(keys, fixtures):
        pair = x['match_id'], x['event_id']
        start, update = r.parse(x['kickoff_utc']), r.parse(x['update_utc'])
        if not all(pair) or counts[k] != 1 or ids[pair] != 1 or k not in agenda:
            continue
        if r.parse(agenda[k]) != start or not update <= captured < start:
            continue
        yield k, groups(offers[pair]), dict(actualizacion=r.iso(update), partido_id=pair)


def fd_groups(row):
    # Solo columnas de casas explícitas. Excluir agregados y campos de cierre.
    one, ou = {}, {}
    for book in ('B365', 'BF', 'BFD', 'BS', 'BW', 'BV', 'IW', 'PS', 'P', 'WH',
                 'VC', '1XB', 'BMGM', 'CL', 'LB', 'PP', 'SKB', 'SB', 'SJ'):
        for target, columns in [(one, 'HDA'), (ou, ('>2.5', '<2.5'))]:
            prices = [row.get(book+col) for col in columns]
            try:
                mercado.sin_margen(prices)
            except ValueError:
                continue
            label = 'pinnacle' if book in ('P', 'PS') else book.lower()
            target[label] = list(map(float, prices))
    return one, ou, []


def other(files, agenda, captured):
    aliases = json.loads((STEP/'historicos/alias.json').read_bytes())
    extra = json.loads((STEP/'mercado_2627/clubes.json').read_bytes())
    index = defaultdict(list)
    for k in agenda:
        index[k[0], k[1], normal(k[3]), normal(k[4])].append(k)
    rows = defaultdict(list)
    for rec in parse_csv(files['fixtures.csv']):
        code = rec['Div']
        if code not in cobertura.LEAGUES or code == 'E0' or any(rec.get(k) for k in ['FTHG','FTAG','FTR']):
            continue
        try:
            date = datetime.strptime(rec['Date']+' '+rec['Time'], '%d/%m/%Y %H:%M')
        except (KeyError, ValueError, TypeError):
            continue
        start = date.replace(tzinfo=ZoneInfo('Europe/London'))
        def team(field):
            t = rec[field].strip()
            return aliases[code].get(t, normal(extra.get(code, {}).get(t, t)))
        matches = index[cobertura.LEAGUES[code], date.date().isoformat(), team('HomeTeam'), team('AwayTeam')]
        if len(matches) == 1 and captured < start and start == r.parse(agenda[matches[0]]):
            rows[matches[0]].append(rec)
    for key, items in rows.items():
        if len(items) == 1:
            yield key, fd_groups(items[0]), dict(actualizacion=None)


def load(folder, agenda):
    meta = json.loads((folder/'meta.json').read_bytes())
    who = meta['fuente']
    required = {OM: {'odds_markets_2627.csv','odds_fixtures_2627.csv'}, FD: {'fixtures.csv'}}[who]
    if set(meta['sha256']) != required or folder.name != meta['lote']:
        raise ValueError('Datos de origen incoherentes')
    files = {k:(folder/k).read_bytes() for k in required}
    if any(sha(raw) != meta['sha256'][k] for k, raw in files.items()):
        raise ValueError('Cambió el archivo de origen')
    when = r.parse(meta['capturado'])
    if meta['publicado'] and r.parse(meta['publicado']) > when:
        raise ValueError('Revisión futura')
    return meta, (english if who == OM else other)(files, agenda, when)
