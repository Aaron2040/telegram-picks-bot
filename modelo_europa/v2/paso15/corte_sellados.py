"""python -m modelo_europa.v2.paso15.corte_sellados [--refrescar]

Solo lectura sobre emisiones. Caché privada de finales, tabla pública agregada.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import json
import math
import os
from pathlib import Path
from statistics import mean
import sys
import tempfile
import time
from urllib.request import Request, urlopen

from . import registro as r
from .x5 import registrar as x5

sys.path.insert(0, str(r.MOD))
import verificar_actas as va

REPORT = r.HERE / 'SELLADOS.md'
CACHE = r.REG.parent / 'finales_sellados.json'
MODELS = ('V2', 'R1.1', 'M1', 'X5.1')
LEAGUES = {va.a.FOLDERS[folder]: code for folder, code in va.LEAGUE.items()}
FIELDS = ['goals', *va.fields, 'possessionPct', 'throwIns']
LABELS = ['Goles', 'Remates', 'Al arco', 'Córners', 'Faltas', 'Amarillas',
          'Expulsiones', 'Fueras de juego', 'Bloqueados', 'Paradas', 'Posesión (pp)',
          'Saques de banda']
API = 'https://site.api.espn.com/apis/site/v2/sports/soccer/'


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(p):
    return json.loads(p.read_bytes())


def atomic(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(text.encode('utf-8'))
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def eligible(row, start):
    return (r.parse(row['inicio']) == start and r.parse(row['emitido']) < start
            and (not row.get('hasta') or row['hasta'] < row['partido'][1]))


def market(rows, base):
    # Fase 2: preferir la principal. Si falta, primera desfasada, sin duplicar el cierre.
    start, issued = r.parse(base['inicio']), r.parse(base['emitido'])
    options = []
    for m in rows:
        if not m.get('M1') or not eligible(m, start):
            continue
        cap, emitted = r.parse(m['captura']), r.parse(m['emitido'])
        if cap > emitted or (m.get('actualizacion') and r.parse(m['actualizacion']) > cap):
            continue
        sync = cap.replace(second=0, microsecond=0) == issued.replace(second=0, microsecond=0)
        options.append((not (sync and emitted <= issued), cap, emitted, m))
    if options:
        late, _, _, item = min(options, key=lambda a: a[:3])
        return item['M1'], late
    return None, False


def load_seals(now):
    base, rivals = x5.paired()
    check(base, 'Falta el registro privado de emisiones')
    # Solo se auditan los lotes existentes. No ejecutar entrenamiento ni emisión.
    proof = read(x5.HERE / 'huellas_previas.json')
    seal = read(x5.SEAL)
    check(x5.proof(seal) == proof['sello_sha256'], 'Sello X5 diferente al publicado')
    files = sorted(x5.BOOK.glob('*.json'))
    check(set(proof['lotes_sha256']) <= {p.stem for p in files}, 'Falta un lote X5 publicado')
    verified = x5.audit(seal)
    extra = {item['id']: item for path in files for item in read(path)}
    check(set(extra) == verified, 'Los lotes cambiaron durante la lectura')
    offers = defaultdict(list)
    for path in sorted((x5.M1 / 'lotes').glob('*.json')):
        batch = read(path)
        meta = batch['datos']
        for m in batch['filas']:
            check(m['lote'] == path.stem == meta['lote'] and m['fuente'] == meta['fuente']
                  and m['captura'] == meta['capturado'], 'Origen de M1 incompatible')
            offers[tuple(m['partido'])].append(m)
    result = {}
    for key, b in base.items():
        game = tuple(b['partido'])
        start = r.parse(b['inicio'])
        if start > now or not eligible(b, start):
            continue
        models = {}
        cal, v = b.get('V2_cal'), b['V2']
        if (cal and r.parse(b['emitido']) <= r.parse(cal['emitido']) < start
                and v['hasta'] < game[1]):
            models['V2'] = dict(v, probabilidad=cal['probabilidad'])
        q = rivals.get(key)
        if q and tuple(q['partido']) == game and eligible(q, start):
            models['R1.1'] = q['panel']
        m, late = market(offers[game], b)
        if m:
            models['M1'] = m
        if key in extra:
            models['X5.1'] = extra[key]['prediccion']
        if models:
            identity = (game[0], start, *game[3:])
            check(identity not in result, 'Encuentro duplicado')
            result[identity] = (key, models, late)
    return result


def fetch(url):
    for retry in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=18) as resp:
                return json.load(resp)
        except (OSError, json.JSONDecodeError):
            if retry == 2:
                raise
            time.sleep(2 ** retry)


def sides(items):
    by_side = {i['homeAway']: i for i in items}
    check(len(items) == 2 and set(by_side) == {'home', 'away'}, 'Localía ambigua')
    return by_side['home'], by_side['away']


def ft(event):
    status = event['status']['type']
    return status['completed'] is True and status['name'] in ('STATUS_FULL_TIME', 'STATUS_FINAL')


def club(code, name):
    name = {'Oud-Heverlee Leuven': 'OH Leuven'}.get(name, name)
    return va.fold(va.EMAP.get(name, va.name(code[:3].upper(), name)))


def find(events, code, start, home, away):
    pair = tuple(map(va.fold, (home, away)))
    hits = []
    for e in events:
        c = e['competitions'][0]
        if r.parse(e['date']) != start or r.parse(c['date']) != start:
            continue
        names = tuple(club(code, t['team']['displayName']) for t in sides(c['competitors']))
        if names == pair:
            hits.append(e)
    check(len(hits) <= 1, 'Acta ambigua')
    return hits[0] if hits else None


def detail(event, summary):
    head = summary['header']
    comp = head['competitions'][0]
    check(str(head['id']) == str(comp['id']) == str(event['id'])
          and r.parse(comp['date']) == r.parse(event['date']), 'Cambió la identidad del acta')
    if not ft(event) or not ft(comp):
        return None
    match = sides(comp['competitors'])
    listing = sides(event['competitions'][0]['competitors'])
    goals = [int(t['score']) for t in match]
    check(goals == [int(t['score']) for t in listing] and min(goals) >= 0,
          'El resumen y el marcador final difieren')
    def ids(pair):
        return [str(t['team']['id']) for t in pair]
    check(ids(match) == ids(listing), 'Equipos diferentes')
    boxes = summary.get('boxscore', {}).get('teams') or []
    if len(boxes) == 2:
        boxes = sides(boxes)
        check(ids(boxes) == ids(match), 'Estadísticas de otros equipos')
    else:
        boxes = [{}, {}]
    stats = []
    for goal, team in zip(goals, boxes):
        values = {x['name']: x.get('displayValue') for x in team.get('statistics', [])}
        row = [goal]
        for field in FIELDS[1:]:
            raw = values.get(field)
            value = None if raw in (None, '', '-', '--', 'N/A') else float(str(raw).rstrip('%'))
            check(value is None or (math.isfinite(value) and value >= 0), 'Estadística inválida')
            row.append(value)
        stats.append(row)
    return dict(event=event['id'], start=event['date'], stats=stats)


def finals(games, now, cache, refresh=False, get=fetch):
    groups = defaultdict(list)
    result = {}
    for identity, (key, _, _) in games.items():
        league, start, home, away = identity
        saved = cache.get(key)
        if saved and not refresh and r.parse(saved['checked']) - start > timedelta(days=2):
            check(r.parse(saved['start']) == start, 'Cambio de horario en un final')
            result[key] = saved
            continue
        code = LEAGUES[league]
        groups[code, start.strftime('%Y%m%d')].append((start, home, away, key))

    def day(item):
        (code, date), fixtures = item
        url = API + code + '/'
        events = get(url + 'scoreboard?dates=' + date)['events']
        for start, home, away, key in fixtures:
            e = find(events, code, start, home, away)
            if e is None:
                print('Revisar identidad u horario:', code, date, home, away)
            if not e or not ft(e):
                continue
            row = detail(e, get(url + 'summary?event=' + str(e['id'])))
            if row:
                yield key, dict(row, checked=r.iso(now))

    with ThreadPoolExecutor(max_workers=3) as pool:
        for batch in pool.map(lambda group: list(day(group)), groups.items()):
            result.update(batch)
    check(not set(cache).difference(result), 'Falta un final anterior. Se conserva la tabla previa.')
    check(len({v['event'] for v in result.values()}) == len(result), 'Acta duplicada')
    return result

def score(model, pred, actual):
    h, a = (row[0] for row in actual)
    outcome = 0 if h > a else 1 if h == a else 2
    p = pred['probabilidad']
    check(len(p) == 3 and all(0 <= v <= 1 for v in p)
          and math.isclose(sum(p), 1, abs_tol=1e-6), '1X2 inválido')
    top = [(m['local'], m['visita']) for m in pred['marcadores'][:3]]
    check(len(set(top)) == 3, 'Faltan marcadores distintos')
    if model == 'M1':
        estimates = [[x] for x in pred['medias']]
    elif model == 'R1.1':
        estimates = [[x] for x in pred['goles']]
    else:
        estimates = pred['estimacion']
    check(len(estimates) == 2, 'Falta un equipo')
    errors = defaultdict(list)
    for team, obs in zip(estimates, actual):
        for i, (x, y) in enumerate(zip(team, obs)):
            if x is not None and y is not None:
                check(math.isfinite(x) and x >= 0, 'Media inválida')
                errors[i].append(abs(x - y))
    return dict(sign=p.index(max(p)) == outcome, top1=top[0] == (h, a),
                top3=(h, a) in top, loss=-math.log(p[outcome]) if p[outcome] else math.inf,
                rps=((p[0] - (outcome == 0))**2 + (p[2] - (outcome == 2))**2) / 2,
                errors=errors)


def number(x, digits=4):
    return f'{x:.{digits}f}'.replace('.', ',')


def metrics(rows):
    lines = ['| Modelo | Partidos | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS |',
             '|:--|--:|--:|--:|--:|--:|--:|']
    for model in MODELS:
        values = [game[model] for game in rows if model in game]
        n = len(values)
        cells = ['—'] * 5
        if n:
            counts = [sum(v[k] for v in values) for k in ('sign', 'top1', 'top3')]
            cells = [f'{c} ({number(100*c/n, 1)} %)' for c in counts]
            cells.extend(number(mean(v[k] for v in values)) for k in ('loss', 'rps'))
        lines.append(f'| {model} | {n} | ' + ' | '.join(cells) + ' |')
    return lines


def errors(rows):
    lines = ['| Estadística | ' + ' | '.join(MODELS) + ' |', '|:--|--:|--:|--:|--:|']
    for i, label in enumerate(LABELS):
        cells = []
        for model in MODELS:
            values = [err for game in rows if model in game
                      for err in game[model]['errors'].get(i, [])]
            cells.append(f'{number(mean(values), 3)} ({len(values)})' if values else '—')
        lines.append('| ' + label + ' | ' + ' | '.join(cells) + ' |')
    return lines


def report(games, finished, now):
    rows, leagues, staggered = [], Counter(), 0
    for identity, (key, forecasts, late) in games.items():
        if key not in finished:
            continue
        actual = finished[key]['stats']
        rows.append({m: score(m, p, actual) for m, p in forecasts.items()})
        leagues[identity[0]] += 1
        staggered += late
    common = [g for g in rows if all(m in g for m in MODELS)]
    coverage = ', '.join(f'{k} ({n})' for k, n in sorted(leagues.items()))
    return '\n'.join([
        '# Seguimiento de pronósticos sellados · 2026/27', '',
        f'Corte del {now:%d/%m/%Y a las %H:%M UTC}. **{len(rows)} partidos finalizados**. {coverage}.',
        '', '## Acumulado por modelo', '', *metrics(rows),
        '', '## Mismos partidos para los cuatro modelos', '', *metrics(common),
        '', f'Hay {staggered} partidos con captura de M1 desfasada respecto a la emisión de V2. '
        'Solo cuentan emisiones y capturas anteriores al inicio. Para M1 se prefiere la captura '
        'principal y, si falta, la primera válida desfasada. Las comparaciones son descriptivas.',
        '', '## Error absoluto medio por equipo', '',
        'Cada celda muestra el error de la previsión sin redondear y, entre paréntesis, el número '
        'de observaciones de equipo. El guion indica falta de cobertura. La posesión se mide en puntos porcentuales.',
        '', *errors(rows),
        '', '## Error en partidos comunes', '', *errors(common),
        '', '## Método y ejecución', '',
        '- 1X2 cuenta aciertos del signo más probable. Principal y Top 3 cuentan marcadores exactos. '
        'Log loss usa logaritmo natural y RPS se divide entre dos. En ambos, menos es mejor.',
        '- V2 usa su 1X2 calibrado y su lista original. M1 y R1.1 solo sellan medias de goles entre las cantidades.',
        '- Fuente de finales y estadísticas: [ESPN](https://www.espn.com/soccer/scoreboard). '
        'Se comprueban hora UTC, local, visitante, estado final y concordancia con el acta. '
        'Los datos recientes pueden corregirse.',
        '- Desde la raíz, con los registros privados locales, ejecuta '
        '`python -m modelo_europa.v2.paso15.corte_sellados`. '
        'Añade `--refrescar` para consultar también las actas consolidadas. '
        'Cada ejecución recompone el acumulado sin duplicar partidos. Solo se publica esta tabla agregada.',
        '- La tarea local revisa los finales cada hora y al iniciar sesión. '
        'Solo publica cambios de contenido en esta rama. El corte corresponde al último cambio publicado. '
        '[Instrucciones de seguimiento](auto/SEGUIMIENTO.md).',
        ''])


def generate(refresh=False, save_cache=True):
    now = r.now()
    games = load_seals(now)
    finished = finals(games, now, read(CACHE) if CACHE.exists() else {}, refresh)
    check(finished, 'Sin finales verificados. No se reemplaza el informe.')
    text = report(games, finished, now)
    if save_cache:
        atomic(CACHE, json.dumps(finished, allow_nan=False))
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refrescar', action='store_true')
    args = parser.parse_args()
    text = generate(args.refrescar)
    atomic(REPORT, text)
    print(text)


if __name__ == '__main__':
    main()
