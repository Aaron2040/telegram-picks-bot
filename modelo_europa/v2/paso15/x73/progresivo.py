"""Emisiones privadas antes de la puntuación. No se usan las etiquetas de evaluación como entradas."""
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import numpy as np
import lightgbm as lgb
from . import especialistas as s


def eligible(day, week, days, weeks, valid):
    return np.flatnonzero(valid & (days<day) & (weeks<week))


def rolling(X, y, keys, j, folder):
    days=np.array([s.source.day(k[0]) for k in keys])
    weeks=np.array([k[2] for k in keys])
    valid=np.isfinite(y[:,:,j]).all(1)
    groups=defaultdict(list)
    for i,(day,week) in enumerate(zip(days,weeks)):
        if week>=2:
            groups[day,week].append(i)
    preds=np.full((len(keys),2),np.nan)
    alpha=np.zeros(len(keys))
    trace=[]
    minimum=30 if j==11 else 100
    last=None
    for (day,week),ids in sorted(groups.items()):
        train=eligible(day,week,days,weeks,valid)
        n=len(train)
        if n<minimum:
            continue
        s.check(days[train].max()<day and weeks[train].max()<week,'Fuga de fecha o jornada')
        pos=days[train[int(.7*n)]]
        early=train[days[train]<pos]
        late=train[days[train]>=pos]
        calibrated=len(early)>=20 and len(late)>=10
        if calibrated:
            model=s.train(X[early,:,j],y[early,:,j],j)
            alpha[ids]=s.dispersion(y[late,:,j],s.predict(model,X[late,:,j]))
        model=s.train(X[train,:,j],y[train,:,j],j)
        preds[ids]=s.predict(model,X[ids,:,j])
        last=model
        trace.append(dict(objetivo=s.FIELDS[j],fecha=keys[ids[0]][0],jornada=int(week),
                          entrenados=n,ultima_fecha=keys[train[-1]][0],
                          ultima_jornada=int(weeks[train].max()),calibracion=len(late) if calibrated else 0,
                          alpha=float(alpha[ids[0]]),partidos=len(ids),
                          huella=hashlib.sha256(model.model_to_string().encode()).hexdigest()))
    if last is not None:
        last.save_model(str(folder/(s.FIELDS[j]+'.txt')))
    return preds,alpha,trace


def load_inputs():
    keys,seasons,y=s.games()
    keys=[k for k,t in zip(keys,seasons) if t==2026]
    y=y[seasons==2026]
    check=s.check
    check(keys==sorted(keys) and len(keys)==1410,'Muestra incompatible')
    return keys,y


def write_forecasts():
    cfg=json.loads((s.HERE/'ajuste.json').read_bytes())
    for k,h in cfg['huellas'].items():
        s.check(s.digest(s.HERE/k)==h,'Código histórico modificado')
    folder=s.PRIVATE/'progresivos'
    folder.mkdir(parents=True,exist_ok=False)
    keys,y=load_inputs()
    X,cuts=s.features(keys,np.full(len(keys),2026),y)
    s.check(all(d<k[0] and w<k[2] for k,(d,w) in zip(keys,cuts)),'Fuera de corte')
    p=np.full(y.shape,np.nan)
    alpha=np.zeros((len(keys),len(s.FIELDS)))
    trace=[]
    for j in s.HIST:
        spec=cfg['especialistas'][s.FIELDS[j]]
        path=s.PRIVATE/'historicos'/(s.FIELDS[j]+'.txt')
        s.check(s.digest(path)==spec['sha256'],'Modelo histórico distinto')
        model=lgb.Booster(model_file=str(path))
        p[:,:,j]=s.predict(model,X[:,:,j])
        alpha[:,j]=spec['alpha'] or 0.
    for j in s.ROLL:
        p[:,:,j],alpha[:,j],log=rolling(X,y,keys,j,folder)
        trace.extend(log)
        print(s.FIELDS[j],len(log),sum(r['partidos'] for r in log),flush=True)
    p[:,:,10]*=100/p[:,:,10].sum(1,keepdims=True)
    file=folder/'predicciones.npz'
    np.savez_compressed(file,keys=np.asarray(keys,str),p=p,alpha=alpha)
    s.write(s.HERE/'cortes.csv',trace)
    s.save(s.HERE/'emisiones.json',dict(utc=datetime.now(timezone.utc).isoformat(),
        sha256=s.digest(file),huellas={f:s.digest(s.HERE/f) for f in
        ('progresivo.py','ajuste.json','cortes.csv')}))


if __name__=='__main__':
    write_forecasts()
