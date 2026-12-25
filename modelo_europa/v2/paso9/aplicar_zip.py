"""Recalcula la V2 del panel sin sustituir Híbrido, J2 ni las proyecciones archivadas."""
from datetime import date, timedelta
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
P8 = HERE.parent / 'paso8'
sys.path[:0] = [str(HERE.parents[2]), str(P8)]
from modelo_europa.v2.goles_zip import Modelo, PESO_V2, PESO_REMATES, MEDIA_VIDA, RIDGE
from modelo_europa.previa_sim import reconcile
import novedades as prior
import medir_siete as evaluation


def run():
    matches = prior.matches()
    engine = Modelo(matches, int(prior.FREEZE[:4]))
    end = str(date.fromisoformat(prior.FREEZE) + timedelta(days=1))
    previous = prior.read(P8/'resultados/panel.json')
    audit = prior.read(P8/'resultados/previsiones_auditoria.json')
    subjects = {(m.day, m.league, m.panel['local'], m.panel['visita']):m
                for m in matches if m.panel and m.week >= 2}
    assert len(subjects) == len(audit)
    future = []
    for row in audit:
        fixture = tuple(row[k] for k in ('fecha','liga','local','visita'))
        match = subjects.pop(fixture)
        g = match.panel
        base = g.get('movil') or g.get('hibrido') or g
        cutoff = min(match.day, end)
        if base.get('hasta') and base['hasta'] >= cutoff:
            raise ValueError(f'Fecha incompatible {fixture}')
        raw = engine.predict(match, cutoff)
        if raw is None:
            raise ValueError(f'Historial insuficiente {fixture}')
        blend = raw**PESO_V2 * np.maximum(.05,np.asarray(base['estimacion'])[:,0])**(1-PESO_V2)
        row['ANT'] = row['V2']
        mu = np.array(row['V2']['estimacion'],float)
        mu[:,0] = blend
        row['V2'] = {'estimacion':reconcile(mu).tolist()}
        row['corte'] = cutoff
        if match.score is None:
            future.append(g['key'])
    assert not subjects
    # El evaluador de la fase anterior escribe únicamente en el nuevo directorio.
    prior.OUT = evaluation.OUT = HERE/'resultados'
    evaluation.LABELS.update(ANT='V2 anterior',V2='V2 con entrenamiento de goles')
    prior.write('previsiones_auditoria.json',audit)
    prior.write('extras.json',previous['extras'])
    evaluation.evaluate_six(matches)
    new = prior.read(prior.OUT/'panel_previo.json')
    for key in ('extras','extraStats','extrasCoverage'):
        new[key] = previous[key]
    for key,row in new['juegos'].items():
        old = previous['juegos'][key]
        row['equipos'] = old['equipos']
        # Último resultado disponible en la liga antes del inicio de la jornada.
        last = max(str(date.fromordinal(d)) for d,_,_,_,_,week in engine.partidos[row['liga']]
                   if str(date.fromordinal(d)) < row['corte'] and week < row['jornada'])
        row['hasta'] = max(last, old.get('hasta') or '')
    new['metodo'] = dict(version='goles_zip', media_vida=MEDIA_VIDA, ridge=RIDGE,
                         peso_remates=PESO_REMATES, peso_v2=PESO_V2,
                         jornadas=len(engine.cache),remates=len(engine.remates),
                         previos=sum(m.week==0 for m in matches))
    prior.write('panel.json',new)
    prior.write('futuros.json', {k:new['juegos'][k] for k in future})
    print(new['metodo'],len(future),'programados')

if __name__=='__main__':
    run()
