"""Ajustar y congelar antes del único examen de 2026/27."""
from pathlib import Path
from datetime import datetime, timezone
from hashlib import sha256
import json
from .modelo import fit_dynamics, fit_frank, require
from ..x6 import motor as m

HERE = Path(__file__).resolve().parent
PARAM = HERE/'ajuste.json'


def fingerprint(rows):
    return sha256(json.dumps(rows, sort_keys=True, separators=(',',':')).encode()).hexdigest()


def code(filename):
    return sha256((HERE/filename).read_text(encoding='utf8').encode()).hexdigest()


def training():
    history, targets = m.read(2024)
    cfg = (3,365,0)
    proxy = m.forecast(history, sorted(targets), 2024, [cfg])[cfg]
    rows = []
    for key, y in sorted(targets.items()):
        when, league, week, a, b = key
        value = proxy[key]
        require('2024-07-01' <= when < '2025-07-01' and value['hasta'] < when,
                'Corte de desarrollo inválido')
        require(a.startswith(league+'/') and b.startswith(league+'/') and a != b,
                'Cruce incompatible')
        mu = value['V2'][2][:,0].tolist()
        rows.append((m.day(when), (a,b), mu, y[:,0].astype(int).tolist()))
    require(len(rows)==3208, 'Cobertura inesperada')
    return rows


def fit():
    if PARAM.exists():
        raise FileExistsError('Ya hay parámetros congelados')
    rows = training()
    theta = fit_frank(rows)
    sigma = fit_dynamics(rows)
    result = dict(n=len(rows), fechas=len({row[0] for row in rows}),
                  theta=theta, sigma_ataque=sigma[0], sigma_defensa=sigma[1],
                  huella_muestra=fingerprint(rows),
                  huellas={k:code(k) for k in ('experimentos.md','modelo.py','ajustar.py')},
                  utc=datetime.now(timezone.utc).isoformat())
    with PARAM.open('x', encoding='utf8', newline='\n') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print('Congelados', len(rows), theta, sigma)


if __name__ == '__main__':
    fit()
