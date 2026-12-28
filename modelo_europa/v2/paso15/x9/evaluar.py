"""Una comparación descriptiva, sin ajustes ni escritura fuera de X9."""
from datetime import datetime, timezone
from hashlib import sha256
from unittest.mock import patch
import json
import numpy as np

from .. import capas, registro
from ..r3 import datos
from ..x7.comparar import score
from .entrenar import MOD, HERE, PATH, code
from .modelo import predict

OUT = HERE / 'comparacion.json'
HITS = ('top3', 'signo', 'principal', 'favorita_X', 'acierto_X', 'principal_11')
METRICS = HITS + ('logloss', 'loss_marcador', 'RPS', 'prob_X', 'Brier_X', 'top3_en_X')


def read_inputs():
    v = MOD/'v2'
    with patch.multiple(registro, BASE=MOD/'salida/temporada_2627.json',
                        V2=v/'paso14/resultados/panel.json'), patch.multiple(
            datos, PREVIOUS=v/'paso15/r2/resultado/partidos.csv',
            RATES=v/'paso13/resultados/modelos.npz'):
        return datos.frozen()


def forecast(g, ref, params):
    if not (ref.through and ref.through < g.day <= '2026-12-22'
            and g.day >= '2026-07-01' and g.week >= 2):
        raise ValueError('Partido o fecha de información fuera de protocolo')
    matrix, a = predict(ref.mu, params)
    european, b = predict(ref.uefa, params)
    p = np.array(capas.calibrated(datos.sign_probs(european)))
    return matrix, p, max(a,b)


def aggregate(rows):
    days, idx = np.unique([g.day for g, *_ in rows], return_inverse=True)
    n = len(days)
    w = np.random.default_rng(2627).multinomial(n, np.full(n,1/n), size=10000)
    info = dict(n=len(rows), fechas=n, empates=sum(y[0]==y[1] for _,y,*_ in rows))
    for key in METRICS:
        a, b = np.array([(base[key], exp[key]) for _,_,base,exp in rows], float).T
        valid = np.isfinite(a) & np.isfinite(b)
        if not valid.any():
            info[key] = None
            continue
        d = b[valid] - a[valid]
        ids = idx[valid]
        den = w @ np.bincount(ids, minlength=n)
        num = w @ np.bincount(ids, weights=d, minlength=n)
        ci = np.quantile(num[den>0]/den[den>0], [.025,.975])
        item = dict(n=int(valid.sum()), V2=float(a[valid].mean()), X9=float(b[valid].mean()),
                    diferencia=float(d.mean()), IC95=ci.tolist(), muestras=int((den>0).sum()))
        if key in HITS or key == 'top3_en_X':
            item.update(v2_n=int(a[valid].sum()), x9_n=int(b[valid].sum()),
                        gana=int((d>0).sum()), pierde=int((d<0).sum()))
        info[key] = item
    return info


def discard(table):
    hit = [table[k]['diferencia'] for k in ('top3','signo')]
    return (min(hit)<0 or max(hit)==0 or
            any(table[k]['diferencia']>0 for k in ('logloss','loss_marcador')))


def main():
    if OUT.exists():
        raise FileExistsError('Comparación realizada')
    locked = json.loads(PATH.read_bytes())
    if locked['codigo'] != code() or locked['n'] != 3208:
        raise ValueError('Ha cambiado el ajuste o el protocolo')
    refs, truth = read_inputs()
    games = sorted(refs, key=lambda g:g.key)
    leagues = sorted({g.league for g in games})
    if len(leagues)!=10 or len(games)!=1320 or refs.keys()!=truth.keys():
        raise ValueError('Muestra incompleta')
    baseline = {g:score(capas.poisson(refs[g].mu),
                        np.array(capas.calibrated(refs[g].raw)),truth[g])[0] for g in games}
    if [sum(s[k] for s in baseline.values()) for k in HITS[:3]] != [370,727,125]:
        raise ValueError('No se reproduce V2')
    preds = {g:forecast(g, refs[g], locked['modelo']) for g in games}
    fingerprint = sha256()
    for g,(mat,p,_) in preds.items():
        fingerprint.update(json.dumps(g.key).encode())
        fingerprint.update(mat.astype('<f8').tobytes()+p.astype('<f8').tobytes())
    rows = [(g,truth[g],baseline[g],score(*preds[g][:2], truth[g])[0]) for g in games]
    table = aggregate(rows)
    result = dict(utc=datetime.now(timezone.utc).isoformat(), version=locked['version'],
                  parametros=sha256(PATH.read_bytes()).hexdigest(),
                  previsiones=fingerprint.hexdigest(), mayor_masa_omitida=max(x[2] for x in preds.values()),
                  total=table, por_liga={l:aggregate([r for r in rows if r[0].league==l]) for l in leagues},
                  decision='descartar' if discard(table) else 'solo indicio descriptivo')
    body = json.dumps(result, indent=2, allow_nan=False)
    with OUT.open('x', encoding='utf8', newline='\n') as file:
        file.write(body+'\n')
    print(result['decision'], table['n'], table['fechas'], table['empates'])
    for key in METRICS:
        print(key,table[key])


if __name__=='__main__':
    main()
