"""Comparación retrospectiva. Ejecutar una vez con los artefactos privados de X7.3."""
from datetime import datetime, timezone
from pathlib import Path
import json
import numpy as np
from .modelo import combine, TARGETS, VERSION
from ..x73 import comparar as x
from ..x73 import especialistas as s

HERE = Path(__file__).resolve().parent
INDICES = tuple(s.FIELDS.index(k) for k in TARGETS)


def verify_source():
    for filename in ('ajuste.json','emisiones.json','huellas.json'):
        source = json.loads((s.HERE/filename).read_bytes())
        for file, expected in source['huellas'].items():
            s.check(s.digest(s.HERE/file)==expected, 'X7.3 cambió desde la congelación')
    with (s.HERE/'cortes.csv').open(encoding='utf8') as stream:
        import csv
        for z in csv.DictReader(stream):
            s.check(z['ultima_fecha']<z['fecha'] and int(z['ultima_jornada'])<int(z['jornada']),
                    'Corte no válido')


def summarize(results, mask, dates, league, name, group):
    base, test = (z[mask] for z in results)
    gains = test & ~base
    losses = base & ~test
    v, w = base.mean((1,2)), test.mean((1,2))
    lo,hi = x.bootstrap(v,w,dates[mask])
    return dict(liga=league, objetivo=name, grupo=group, partidos=len(v),
                fechas=len(np.unique(dates[mask])), observaciones=base.size,
                aciertos_v2=int(base.sum()), aciertos_c1=int(test.sum()),
                ganados=int(gains.sum()), perdidos=int(losses.sum()),
                mas=int((w>v).sum()), igual=int((w==v).sum()), menos=int((w<v).sum()),
                v2=v.mean(), c1=w.mean(), delta=(w-v).mean(), ic025=lo, ic975=hi)


def accuracy(keys, truth, base, forecast):
    dates = np.array([k[0] for k in keys])
    leagues = np.array([k[1] for k in keys])
    complete = forecast.specialist[:,INDICES].all(1)
    for scope,cols in [('nueve',s.CORE),('cuatro',INDICES)]:
        y = truth[:,:,cols]
        s.check(np.isfinite(y).all(),'Muestra común incompleta')
        results=[]
        for values in (base,forecast.means):
            mu=values[:,:,cols]
            s.check(np.isfinite(mu).all(),'Falta previsión')
            results.append(np.floor(mu+.5)==np.floor(y+.5))
        for lg in ['Total',*sorted(set(leagues))]:
            mask = np.ones(len(keys),bool) if lg=='Total' else leagues==lg
            for group,subset in [('todos',mask),('cuatro_disponibles',mask&complete)]:
                if subset.any():
                    yield summarize(results,subset,dates,lg,scope,group)


def evaluate():
    verify_source()
    keys,y,base,p,raw,alpha=x.read_panel()
    s.check(len(set(keys))==1320 and len({k[0] for k in keys})==87,'Otra cohorte')
    result=combine(base,raw,alpha,s.FIELDS)
    fixed=[i for i in range(len(s.FIELDS)) if i not in INDICES]
    np.testing.assert_equal(base[:,:,fixed],result.means[:,:,fixed])
    # El enrutador no recibe ni modifica la matriz de goles ni el 1X2 del archivo V2.
    core=list(accuracy(keys,y,base,result))
    stats=x.metrics(base,result.means,result.specialist,p,y,np.nan_to_num(result.dispersion))
    detail=[]
    for row in x.summary(keys,{name:stats[name] for name in TARGETS}):
        if row['metrica']=='NB_vs_Poisson_X73':
            continue
        row['c1']=row.pop('x73')
        row['aciertos_c1']=row.pop('aciertos_x73')
        detail.append(row)
    ref,_=x.apply(base,raw)
    hits=lambda v: int((np.floor(v[:,:,s.CORE]+.5)==np.floor(y[:,:,s.CORE]+.5)).sum())
    s.check(hits(base)==3826 and hits(ref)==3936,'No se reprodujeron los dos antecedentes')
    keep=s.PRIVATE.parent/'control-x73c'/'medias.npz'
    with keep.open('xb') as f:
        np.savez_compressed(f,keys=np.asarray(keys,str),mu=result.means,selected=result.specialist,
                            dispersion=result.dispersion,limited=result.limited)
    s.write(HERE/'comparacion.csv',core)
    s.write(HERE/'especialistas.csv',detail)
    files=('experimentos.md','comparar.py','modelo.py','especialistas.csv','comparacion.csv')
    s.save(HERE/'huellas.json',dict(version=VERSION,utc=datetime.now(timezone.utc).isoformat(),
        referencia_x73=s.digest(s.HERE/'huellas.json'),archivo_v2=s.digest(x.r.V2),
        previsiones_privadas=s.digest(keep),limite_paradas_equipos=int(result.limited.sum()),
        aciertos_x73_completo=hits(ref),huellas={k:s.digest(HERE/k) for k in files}))
    print('Paradas limitadas',result.limited.sum())
    for row in core:
        if row['liga']=='Total':
            print(row)


if __name__=='__main__':
    evaluate()
