"""Captura manual aislada de M1. No escribe en la agenda o el registro de V2."""
import argparse
import json
import os
from pathlib import Path
import tempfile
from collections import Counter
import fuente
from lectura import HERE, r, STEP, VERSION, RHO, load, model
from modelo_europa.v2.paso15 import protocolo

BOOK = fuente.PRIVATE/'lotes'


def slots():
    states = protocolo.state(r.records(protocolo.LOG) + protocolo.history())
    active = {k for k, v in states.items() if v == 'retador'}
    if json.loads((STEP/'r1/config.json').read_bytes())['registro_paralelo']:
        active.add('R1')
    active.add('M1')
    if len(active) > 3:
        raise ValueError('Máximo de tres retadores')
    return sorted(active)


def build(date, key, prices, aux, meta, now):
    one, total, exact = prices
    start, capture = r.parse(date), r.parse(meta['capturado'])
    if not capture <= now < start:
        return None
    raw = dict(uno=one, total=total, exactos=exact)
    return dict(partido=key, inicio=date, captura=meta['capturado'], fuente=meta['fuente'],
                lote=meta['lote'], revision=meta['revision'], origen=meta['origen'],
                precios=raw, M1=model(one, total), **aux)


def store(batch, meta, candidates, now=r.now):
    if not candidates:
        return 0
    batch.mkdir(parents=True, exist_ok=True)
    dst = batch/(meta['lote']+'.json')
    if dst.exists():
        raise FileExistsError('Lote ya sellado')
    with tempfile.TemporaryDirectory(dir=batch) as tmp:
        f = Path(tmp)/'pendiente.json'
        with f.open('x', encoding='utf8') as fp:
            json.dump(dict(datos=meta, version=VERSION, rho=RHO, filas=candidates),
                      fp, allow_nan=False, separators=(',', ':'))
            fp.flush()
            os.fsync(fp.fileno())
        if any(now() >= r.parse(t['inicio']) for t in candidates):
            raise ValueError('Inicio cruzado durante la escritura')
        # Un enlace duro publica un fichero completo y falla si ya existe el destino.
        os.link(f, dst)
    return len(candidates)


def capture(folder, close_only=False):
    agenda = r.calendar()
    meta, records = load(folder, agenda)
    candidates = []
    for key, prices, aux in records:
        if close_only and not 0 < (r.parse(agenda[key])-r.parse(meta['capturado'])).total_seconds() <= 1800:
            continue
        item = build(agenda[key], key, prices, aux, meta, r.now())
        if item:
            candidates.append(item)
    with r.lock(fuente.PRIVATE/'m1.jsonl'):
        active = slots()
        bases = {tuple(b['partido']): b for b in r.wide(r.records()).values()}
        agenda = r.calendar()
        selected = []
        for item in candidates:
            key = tuple(item['partido'])
            if agenda.get(key) != item['inicio']:
                continue
            b = bases.get(key)
            if b and b['inicio'] != item['inicio']:
                continue
            item['base_observada'] = b['emitido'] if b else None
            item['cal_observada'] = b.get('V2_cal', {}).get('emitido') if b else None
            item['emitido'] = r.iso(r.now())
            if r.parse(item['captura']) <= r.parse(item['emitido']) < r.parse(item['inicio']):
                selected.append(item)
        n = store(BOOK, meta, selected)
    print(meta['fuente'], meta['capturado'], 'partidos guardados', n,
          'con M1', sum(t['M1'] is not None for t in selected), 'retadores', active)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--football-data', type=Path, metavar='fixtures.csv',
                       help='Solo fichero descargado manualmente para investigación privada')
    group.add_argument('--informe', action='store_true', help='Solo lectura de las capturas y del ciclo')
    parser.add_argument('--cerca', action='store_true', help='Solo en los 30 minutos previos al inicio')
    args = parser.parse_args()
    if not args.informe:
        slots()
        if args.cerca:
            times = r.calendar()
            if not any((k[0] == 'Premier League') == (args.football_data is None)
                       and 0 < (r.parse(t)-r.now()).total_seconds() <= 1800 for k, t in times.items()):
                print('Ningún inicio de esa fuente en los próximos 30 minutos')
                return
        folder = fuente.manual(args.football_data) if args.football_data else fuente.premier()
        capture(folder, args.cerca)
    from informe import report
    report()


if __name__ == '__main__':
    main()
