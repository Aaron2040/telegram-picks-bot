"""Referencias históricas, en lectura. Nunca se estima un peso de mezcla."""
from itertools import groupby
import re
import unicodedata
from types import SimpleNamespace

from desarrollo import STEP, ROOT, c, read, check, sys, np

HIST = STEP/'historicos'
NOW = STEP/'mercado_2627'
sys.path.insert(0, str(HIST))
import estudio as h
from cobertura import read_csv
from modelo_europa.v2.paso15 import capas, registro


def inputs():
    snap = NOW/'privado/corte.json'
    cut = read(snap)
    folder = ROOT / cut['dir']
    files = [folder/'v2.json', folder/'temporada_2627.json', HIST/'alias.json',
             NOW/'clubes.json', STEP/'capas.py', STEP/'config.json', STEP.parent/'goles_zip.py']
    stamps = {ROOT/k: v for k, v in cut['archivos'].items()}
    for f in files:
        check(c.digest(f) == stamps[f], 'Cambio en la entrada de V2 '+f.name)
    check(read(HIST/'privado/pesos.json')['inputs'] == h.inputs_digest(),
          'Ha cambiado el motor o la fuente de H1/H2')
    files.extend([snap, HIST/'privado/pesos.json', HIST/'privado/auditoria.json',
                  HIST/'estudio.py', HIST/'cobertura.py', HIST/'descarga_fd.py',
                  STEP/'registro.py', STEP/'cuotas.py'])
    return folder, {f.relative_to(ROOT).as_posix(): c.digest(f) for f in files}


def historical_rows():
    # Solo goles y remates para la reproducción de H1/H2. El índice de auditoría
    # fija qué previsiones existían. No se necesitan las cuotas de ninguna casa.
    rows = []
    for year in (2023, 2024, 2025):
        for code, league in c.LEAGUES.items():
            if code == 'DNK':
                continue
            for r in read_csv(c.HIST/f'{year%100}{year%100+1}/{code}.csv'):
                day = h.datetime.strptime(r['Date'], '%d/%m/%Y').date().isoformat()
                clubs = (r['HomeTeam'].strip(), r['AwayTeam'].strip())
                shots = None
                if all(r.get(k, '').strip() for k in ('HS', 'AS', 'HST', 'AST')):
                    shots = ((int(r['HS']), int(r['HST'])), (int(r['AS']), int(r['AST'])))
                    check(all(a >= b >= 0 for a, b in shots), 'Remates incoherentes')
                rows.append(dict(code=code, league=league, day=day, clubs=clubs, year=year,
                                 score=(int(r['FTHG']), int(r['FTAG'])), shots=shots))
    return h.clean(sorted(rows, key=lambda x: (x['day'], x['code'], x['clubs'])))


def cores():
    trace = read(HIST/'privado/auditoria.json')
    audit = {(a['liga'], a['dia'], *a['clubes']): a for a in trace}
    check(len(audit) == len(trace), 'Identidad histórica ambigua')
    rows = historical_rows()
    models = [h.goles_zip.Modelo([h.to_match(x, use) for x in rows if x['year'] < 2025], 2025)
              for use in (False, True)]
    events = [x for x in rows if x['year'] == 2025]
    last, played, result = {}, set(), {}
    for day, group in groupby(events, key=lambda x: x['day']):
        batch = list(group)
        for x in batch:
            lg, clubs = x['league'], x['clubs']
            k = lg, day, *clubs
            if k not in audit:
                continue
            a = audit[k]
            check(all((lg, t) in played for t in clubs) and last[lg] == a['hasta'] < day
                  and tuple(a['goles']) == x['score'], 'Corte H1/H2 incorrecto')
            query = SimpleNamespace(day=day, league=lg, clubs=clubs, week=1)
            preds = {}
            for model, name, field, tops in zip(models, ('B', 'H2'), ('motor', 'historico'),
                                                ('principales', 'principales_h2')):
                mu = model.predict(query, day)
                p, top = h.matrix(mu)
                check(np.allclose(p, a[field], atol=1e-12, rtol=0) and top.tolist() == a[tops],
                      'No se reprodujo el núcleo '+name)
                preds[name] = (p, capas.poisson(mu))
            result[('2025/26', *k)] = (preds, last[lg])
        # Se añaden las observaciones de hoy cuando se han emitido todas las del día.
        daily = h.goles_zip.Modelo([h.to_match(x, True) for x in batch], 2025)
        for model in models:
            for league, items in daily.partidos.items():
                model.partidos[league].extend(items)
            model.remates.update(daily.remates)
            model.cache.clear()
        for x in batch:
            last[x['league']] = day
            played.update((x['league'], team) for team in x['clubs'])
    check(len(result) == len(trace), 'Faltan previsiones H1/H2')
    return result


def norm(name):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', name.lower().replace('ı', 'i')))


def current(folder):
    snapshot, v = read(folder/'temporada_2627.json'), read(folder/'v2.json')
    flags = registro.flags()
    check(v['metodo']['version'] == 'v2_combinada' and snapshot['season'] == '2026/27'
          and flags['calibrar'] and not flags['goles'] and not flags['top3'], 'V2 distinta')
    forecasts = {registro.ident(r): r for r in v['juegos'].values()}
    check(len(forecasts) == len(v['juegos']), 'V2 ambigua')
    aliases, extra = read(HIST/'alias.json'), read(NOW/'clubes.json')
    keys = {}
    with (c.OUT/'partidos.csv').open(encoding='utf8') as f:
        for row in c.csv.DictReader(f):
            if row['temporada'] != '2026/27':
                continue
            code = next(k for k, name in c.LEAGUES.items() if name == row['liga'])
            def team(t):
                return aliases[code].get(t, norm(extra.get(code, {}).get(t, t)))
            key = row['liga'], row['fecha'], team(row['local']), team(row['visitante'])
            check(key not in keys, 'Cruce ambiguo')
            keys[key] = tuple(row[k] for k in c.FIELDS[:5])
    result = {}
    for g in snapshot['games'] + snapshot['historial']:
        if not g.get('real') or g['jornada'] < 2 or g['fecha'] > '2026-12-22':
            continue
        lg, day, week, home, away = ident = registro.ident(g)
        vrow = forecasts[ident]
        check(vrow['hasta'] < vrow['corte'] <= day, 'Fechas V2 inválidas')
        k = keys.get((lg, day, norm(home), norm(away)), ('2026/27', lg, day, home, away))
        check(k not in result, 'Duplicado en V2')
        y = tuple(int(t[0]) for t in g['real'])
        p = np.asarray(capas.signs(vrow, flags))
        z = capas.grid(vrow, flags, purpose='top3')
        check(capas.leading(z, 3) == [(t['local'], t['visita']) for t in vrow['marcadores'][:3]],
              'Marcadores V2 distintos')
        result[k] = ((p, z), y, week, vrow['hasta'])
    check(len(result) == 1320, 'Cambio de instantánea V2')
    return result
