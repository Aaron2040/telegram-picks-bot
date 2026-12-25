"""¿Aporta la fase europea información a los pronósticos de las diez ligas?"""
from collections import defaultdict
import csv
from math import log
from datetime import date,timedelta
from pathlib import Path
import numpy as np
from motor import fit,forecast,rates
from generar import OUT,dump

def evaluate():
    rows=[]
    with (OUT/'entrenamiento_clubes.csv').open(encoding='utf-8-sig') as f:
        for x in list(csv.reader(f,delimiter=';'))[1:]:
            rows.append(dict(fecha=x[0],liga=x[1],ids=x[2:4],goles=list(map(int,x[4:]))))
    leagues=[g for g in rows if g['liga'] not in {'champions','europa','conference'}]
    predictions=[]
    # Cada semana entrena las dos configuraciones desde cero, con el mismo corte.
    start=date(2026,10,1)
    while start.isoformat()<=max(g['fecha'] for g in leagues):
        stop=start+timedelta(days=7)
        test=[g for g in leagues if start.isoformat()<=g['fecha']<stop.isoformat()]
        if test:
            models=[fit(sample,start.isoformat()) for sample in (leagues,rows)]
            for g in test:
                a,b=g['goles'];sign=0 if a>b else 1 if a==b else 2
                values=[]
                for model in models:
                    mu=rates(model,g['liga'],g['ids'])
                    f=forecast(mu)
                    matches=[(v['local'],v['visita'])==(a,b) for v in f['marcadores'][:3]]
                    values.extend([int(matches[0]),int(any(matches)),int(np.argmax(f['probabilidad'])==sign),
                                   -log(f['probabilidad'][sign]),float(np.mean(np.abs(mu-g['goles'])))])
                predictions.append([start.isoformat(),g['fecha'],g['liga'],*g['ids'],*values])
        start=stop
    metrics=['top1','top3','signo','logloss_1x2','mae_goles']
    with (OUT/'validacion_semanal.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['corte','fecha','liga','local','visitante']+[name+'_'+k for name in ['liga','uefa'] for k in metrics])
        w.writerows(predictions)
    x=np.array([p[5:] for p in predictions]).reshape(-1,2,5)
    byday=defaultdict(list)
    for p,(a,b) in zip(predictions,x):byday[p[1]].append(b-a)
    delta=np.stack([np.vstack(v).sum(0) for v in byday.values()])
    weights=np.array(list(map(len,byday.values())))
    sizes=np.random.default_rng(581).multinomial(len(weights),np.full(len(weights),1./len(weights)),size=5000)
    ci=np.quantile(sizes@delta/(sizes@weights)[:,None],[.025,.975],axis=0)
    report=dict(n=len(x),desde=min(byday),hasta=max(byday),fechas=len(weights),
                solo_ligas=dict(zip(metrics,x[:,0].mean(0).tolist())),con_uefa=dict(zip(metrics,x[:,1].mean(0).tolist())),
                ic95_diferencia_por_fecha=dict(zip(metrics,ci.T.tolist())))
    dump('validacion',report)
    print(report)
if __name__=='__main__':evaluate()
