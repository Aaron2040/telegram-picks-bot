"""Inventario previo de X6. El historial HU local solo incluye tres campañas permitidas."""
import sqlite3
import csv
from pathlib import Path
from collections import Counter
from .. import registro as r

HERE=Path(__file__).resolve().parent
DB=HERE.parent/'historico_unificado/privado/historial.sqlite'
FIELDS='goles remates arco corners faltas amarillas expulsiones fueras bloqueados paradas posesion bandas'.split()
ACCESS={'FD':'Football-Data, autorización del titular declarada por usuario',
        'FD+XGM':'Football-Data autorizado y XG Mind, solo posesión según licencia del inventario X1',
        'OF':'OpenFootball, CC0',
        'OM':'Open Matchday, investigación no comercial',
        'OM-actas':'Open Matchday y actas locales, investigación no comercial',
        'UEFA-panel':'Panel internacional del proyecto, solo análisis interno'}
def data(years):
    if not set(years)<={2023,2024,2026}:raise ValueError('Campaña fuera de protocolo')
    with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as conn:
        conn.row_factory=sqlite3.Row
        return [dict(row) for row in conn.execute(
            'SELECT * FROM trayectoria WHERE temporada IN ('+','.join('?' for _ in years)+') ORDER BY fecha,id,lado',years)]

def report():
    rows=data([2023,2024,2026])
    names={g['club'] for g in rows if g['tipo']=='liga'}
    by=Counter((g['club'],g['temporada'],g['tipo']) for g in rows)
    usable=Counter((g['club'],g['temporada'],g['tipo']) for g in rows if g['goles'] is not None)
    sources={}
    for g in rows:sources.setdefault((g['club'],g['temporada']),set()).add(ACCESS[g['origen']])
    with (HERE/'cobertura_equipos.csv').open('w',encoding='utf8',newline='') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow(['club_id','año','liga','copa','uefa','copa_con_goles','uefa_con_goles','fuente_permiso'])
        for y in [2023,2024,2026]:
            active=[t for t in sorted(names) if by[t,y,'liga']]
            print(y,len(active),[sum(bool(by[t,y,k]) for t in active) for k in ('copa','uefa')])
            for t in sorted(names):
                w.writerow([t,y,*[by[t,y,k] or 'ND' for k in ('liga','copa','uefa')],
                            *[usable[t,y,k] or 'ND' for k in ('copa','uefa')],
                            ' / '.join(sorted(sources.get((t,y),[]))) or 'ND'])
    print('clubes 26 sin liga 23,24,ambas',*[sum(bool(by[t,2026,'liga']) and not any(by[t,y,'liga'] for y in years)
          for t in names) for years in [[2023],[2024],[2023,2024]]])

if __name__=='__main__':report()
