"""Única evaluación de la decisión registrada en seleccion.json."""
import csv
import json
from collections import Counter
from datetime import date

import numpy as np
from . import motor as m

OUT=m.HERE
METRICS=['rps','logloss','acierto','ece']


def combine(values):
    """Columnas de totales medios. ECE suma la desviación absoluta por tramo."""
    return np.concatenate((values[...,:3],abs(values[...,3:]).sum(-1,keepdims=True)),axis=-1)


def paired(days,obs):
    dates,index=np.unique(days,return_inverse=True)
    n=len(dates)
    if n<2:
        raise ValueError('Fechas insuficientes para IC')
    weights=np.random.default_rng(m.SEED).multinomial(n,np.full(n,1/n),size=10000)
    multiplicity=(weights@np.bincount(index))[:,None]
    def sample(a):
        sums=np.zeros((n,a.shape[1]))
        np.add.at(sums,index,a)
        return combine((weights@sums)/multiplicity)
    base=sample(obs[0])
    return [np.percentile(sample(v)-base,[2.5,97.5],axis=0) for v in obs[1:]]


def gate(rps_upper,loss_delta):
    return bool(rps_upper<0 and loss_delta<=0)


def coverage(games,rows,cut):
    with (OUT.parent/'x1c/predicciones.csv').open(encoding='utf8') as f:
        used=Counter(row['partido'] for row in csv.DictReader(f))
    records=[]
    for season in [2023,2024]:
        for lg in m.LEAGUES:
            base=[g for g in games if g['y']==season and g['lg']==lg]
            avail=[(g,s) for g,b,s in rows if g['y']==season and g['lg']==lg]
            count=lambda keys:sum(np.isfinite(np.asarray(s)[keys]).all() for _,s in avail)
            records.append(dict(temporada=season,liga=lg,admitidos=len(base),
                solo_pi=sum(m.warm(g) for g in base),
                arco_observado=sum('arco' in g['actual'] for g in base),
                usados=len(avail),descanso=count([0,4]),forma=count([1,5]),
                arco_favor_contra=count([2,3,6,7]),completos_B=count(slice(None)),
                ya_en_X1c=sum(used[m.match(g)]==4 for g,_ in avail),
                desarrollo=sum(g['day']<cut and season==2024 for g,s in avail),
                prueba=sum(g['day']>=cut for g,s in avail)))
    return records


def measure(test,probs):
    days=np.array([r[0]['day'].isoformat() for r in test])
    league=np.array([r[0]['lg'] for r in test])
    full=np.isfinite(m.arrays(test,'X8-B')).all(1)
    y=m.labels(test)
    obs=[m.observation(p,y) for p in probs]
    rows,cal=[],[]
    for key in ['Total',*m.LEAGUES,'B completo']:
        mask=np.ones(len(test),bool) if key=='Total' else full if key=='B completo' else league==key
        parts=[v[mask] for v in obs]
        intervals=paired(days[mask],parts)
        ref=combine(parts[0].mean(0))
        for i,(name,v) in enumerate(zip(m.NAMES,parts,strict=True)):
            avg=combine(v.mean(0))
            rec=dict(grupo=key,modelo=name,n=len(v),fechas=len(set(days[mask])),aciertos=int(v[:,2].sum()))
            for j,k in enumerate(METRICS):
                rec[k]=float(avg[j])
                rec['dif_'+k]=float(avg[j]-ref[j]) if i else ''
                for side,idx in [('inf',0),('sup',1)]:
                    rec[k+'_'+side]=float(intervals[i-1][idx,j]) if i else ''
            rows.append(rec)
            conf=probs[i][mask].max(1)
            for b in range(10):
                inside=np.minimum((10*conf).astype(int),9)==b
                cal.append(dict(grupo=key,modelo=name,desde=b/10,hasta=(b+1)/10,
                    n=int(inside.sum()),confianza=float(conf[inside].mean()) if inside.any() else '',
                    frecuencia=float(v[inside,2].mean()) if inside.any() else ''))
    return rows,cal


def evaluate():
    if (OUT/'prueba.csv').exists():
        raise FileExistsError('Prueba ya medida. Consultar resultados agregados.')
    frozen=json.loads((OUT/'seleccion.json').read_bytes())
    cut=date.fromisoformat(frozen['first_test'])
    games=m.read_games()
    assert m.partition(games)==(cut,frozen['dates'])
    rows=m.features(games)
    train=[r for r in rows if r[0]['y']==2023]
    other=[r for r in rows if r[0]['y']==2024]
    n=frozen['n_dev']
    assert len(train)==frozen['n_train'] and other[n-1][0]['day']<cut==other[n][0]['day']
    test=other[n:]
    cov=coverage(games,rows,cut)
    probs=[m.poisson(train,other)[n:]]
    for v,c in zip(m.NAMES[1:],frozen['configs'],strict=True):
        assert c['model']==v
        learner=m.estimator(train,v,c['depth'],c['trees'])
        raw=learner.predict(m.arrays(test,v),prediction_type='RawFormulaVal',thread_count=1)
        probs.append(m.calibrated(raw,c['T']))
    assert all(p.shape==(len(test),3) for p in probs)
    results,cal=measure(test,probs)
    candidate=next(r for r in results if r['grupo']=='Total' and r['modelo']==frozen['challenger'])
    allowed=gate(candidate['rps_sup'],candidate['dif_logloss'])
    m.save_csv('prueba.csv',results)
    m.save_csv('cobertura.csv',cov)
    m.save_csv('calibracion.csv',cal)
    print('Prueba',cut,test[-1][0]['day'],len(test),'Pasa',allowed)
    for r in results[:3]:
        print(r)


if __name__=='__main__':
    evaluate()
