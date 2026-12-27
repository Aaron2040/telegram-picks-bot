"""Capa de lectura del panel. Aplicar siempre después de calcular los pronósticos."""
from collections import Counter
import json
import unicodedata

from modelo_europa.v2.paso15 import registro as r

CACHE = r.REG.parent / 'panel_espn.json'


def stamp(path):
    if path.parent.parent != r.LOTES:
        return 0
    try:
        return CACHE.stat().st_mtime_ns
    except FileNotFoundError:
        return 0


def identity(card):
    text = unicodedata.normalize('NFKD', card['name'].casefold())
    return card['club'], ''.join(c for c in text if c.isalnum())


def attach_players(cards, roster):
    # Las fichas no conservan el ID del proveedor. Solo emparejar nombres únicos por club.
    counts = Counter(identity(card) for card in cards)
    actual = Counter(identity(card) for card in roster)
    unique = {identity(c): c for c in cards if counts[identity(c)] == 1}
    for player in roster:
        key = identity(player)
        card = unique.get(key) if key[1] and actual[key] == 1 else None
        if not card:
            card = dict(name=player['name'], club=player['club'], before=False, shirt=None,
                        shirtDate=None, stats=[[None]*5 for _ in player['values']])
            cards.append(card)
        card.update(played=True, starter=player['starter'], actualName=player['name'],
                    matchShirt=player['matchShirt'], own=player['own'])
        for fields, value in zip(card['stats'], player['values']):
            fields[1] = value


def restore(data):
    """Solo restituir fichas con acta completa. La fila nacional tiene prioridad."""
    try:
        cache = json.loads(CACHE.read_bytes())
    except (OSError, ValueError):
        return {}
    present = {r.gid(g) for g in data['games'] + data.get('historial', [])}
    keys = {g['key'] for g in data['games'] + data.get('historial', [])}
    for identity, g in cache.get('recuperados', {}).items():
        row = cache['rows'].get(identity)
        if not row or identity in present or g['key'] in keys or identity != r.gid(g):
            continue
        planned = g.get('hibrido', {}).get('previaXI', {}).get('inicio')
        start = r.parse(row['start'])
        if start >= r.now() or (planned and start != r.parse(planned)):
            continue
        data['games'].append(g)
        keys.add(g['key'])
    return cache


def attach(data, players, cache=None):
    if cache is None:
        try:
            cache = json.loads(CACHE.read_bytes())
        except (OSError, ValueError):
            return
    if not cache:
        return
    for g in data['games']:
        if g.get('real') is not None:
            continue
        row = cache['rows'].get(r.gid(g))
        if not row:
            continue
        start = g.get('hibrido', {}).get('previaXI', {}).get('inicio')
        if start and r.parse(row['start']) != r.parse(start):
            continue
        if r.parse(row['start']) >= r.now():
            continue
        g['real'] = [team[:10] for team in row['stats']]
        g['finalESPN'] = True
        for index, field in ((10, 'posesion'), (11, 'bandas')):
            values = [team[index] for team in row['stats']]
            if any(v is not None for v in values):
                g[field] = dict(g.get(field) or {}, real=values)
        attach_players(players['cards:'+g['key']], row['players'])


def comparison(game,base,start):
    if not game.get('real') or not base or not start or not base.get('V2_cal'):
        return None
    if tuple(base['partido']) != r.ident(game) or r.parse(base['inicio']) != r.parse(start):
        return None
    cal=base['V2_cal']
    if not r.parse(base['emitido']) <= r.parse(cal['emitido']) < r.parse(start):
        return None
    def sealed(pred,when,probs):
        return dict(utc=when,probabilidad=probs,estimacion=pred['estimacion'],
                    top=[[s['local'],s['visita']] for s in pred['marcadores'][:3]])
    return {'V2':sealed(base['V2'],cal['emitido'],cal['probabilidad']),
            'Híbrido J2':sealed(base['H'],base['emitido'],base['H']['probabilidad'])}


def attach_sealed(games):
    index=r.wide(r.records())
    calendar=r.calendar()
    for g in games:
        if not g.get('real'):
            continue
        start=calendar.get(r.ident(g))
        scheduled=g.get('hibrido',{}).get('previaXI',{}).get('inicio')
        if start and scheduled and r.parse(start)!=r.parse(scheduled):
            continue
        pair=comparison(g,index.get(r.gid(g)),start)
        if pair:
            g['sellados']=pair
