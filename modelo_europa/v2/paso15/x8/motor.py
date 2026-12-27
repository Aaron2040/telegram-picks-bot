"""X8 en papel. Los únicos resultados admitidos son los de desarrollo."""
import csv
import itertools
import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

import numpy as np
from catboost import CatBoostClassifier, __version__
from ..x1.desarrollo import datos as d
from ..x1c import rodante as core
from ..x1c.informe import match

HERE = Path(__file__).resolve().parent
LEAGUES = tuple(d.src.CODES)
# Fechas de comienzo de J7 y aplazados de J1-J6 según calendarios autorizados.
J7 = dict(zip(LEAGUES, ('09-30','09-26','09-30','10-06','09-29',
                       '09-30','09-28','09-15','09-29','09-01'), strict=True))
LATE = {('ENG','10-03','Luton'), ('ESP','12-23','Ath Madrid'),
        ('NED','11-02','Ajax'), ('TUR','11-08','Samsunspor'),
        ('BEL','09-27','Antwerp'), ('BEL','09-28','Club Brugge'),
        ('BEL','09-28','RWD Molenbeek')}
NAMES = ['Núcleo','X8-A','X8-B']
SEED = 2627


def warm(g):
    lg, day = g['lg'], g['day'].strftime('%m-%d')
    return g['y'] == 2023 and g['day'].year == 2023 and (day < J7[lg] or (lg,day,g['teams'][0]) in LATE)


def read_games():
    # El lector X1 proyecta hechos deportivos y nunca las columnas de cuotas.
    data = Path(os.getenv('X8_ROOT', HERE.parents[3]))/'modelo_europa/datos'
    with patch.multiple(d.src, DATA=data, MOD=data.parent):
        games = d.domestic()
    if {g['y'] for g in games} != {2023,2024}:
        raise ValueError('Temporada prohibida')
    for lg in LEAGUES:
        league = [g for g in games if g['y']==2023 and g['lg']==lg]
        count = Counter(t for g in league if warm(g) for t in g['teams'])
        if set(count) != {t for g in league for t in g['teams']} or set(count.values()) != {6}:
            raise ValueError(('Jornadas iniciales', lg, count))
    return games


def pi(rating):
    return math.copysign(10**(abs(rating)/3)-1, rating)


def extras(history, day):
    recent = history[-5:]
    rest = (day-recent[-1][0]).days if recent else np.nan
    five = [sum(v)/5 if len(v)==5 and None not in v else np.nan
            for v in [[t[j] for t in recent] for j in (1,2,3)]]
    return [rest, *five]


def features(games):
    ratings = defaultdict(lambda: [0.,0.])
    stats = defaultdict(list)
    rows = []
    last = None
    for day, group in itertools.groupby(games, key=lambda g:g['day']):
        if last is not None and day<=last:
            raise ValueError('Orden cronológico')
        last = day
        batch = []
        clubs = set()
        for g in group:
            if g['y'] not in (2023,2024):
                raise ValueError('Temporada prohibida')
            lg = g['lg']
            h,a = [(lg,t) for t in g['teams']]
            if h==a or {h,a} & clubs:
                raise ValueError('Club repetido en la fecha')
            clubs.update((h,a))
            delta = pi(ratings[h][0])-pi(ratings[a][1])
            batch.append((g,h,a,delta))
            if not warm(g):
                basic = [*ratings[h],*ratings[a],delta,*[float(lg==k) for k in LEAGUES]]
                more = extras(stats[h],day)+extras(stats[a],day)
                rows.append((g,basic,more))
        # Ningún resultado del día entra en las entradas de ese mismo día.
        for g,h,a,delta in batch:
            x,y = g['actual']['goles']
            e = x-y-delta
            u = .06*math.copysign(3*math.log10(1+abs(e)), e)
            ratings[h][0] += u
            ratings[h][1] += .6*u
            ratings[a][1] -= u
            ratings[a][0] -= .6*u
            if warm(g):
                continue
            shots = g['actual'].get('arco',(None,None))
            for i,club in enumerate((h,a)):
                points = 1 if x==y else int((x>y)==(i==0))*3
                stats[club].append((day,points,shots[i],shots[1-i]))
    return rows


def partition(games):
    dates = sorted({g['day'] for g in games if g['y']==2024})
    boundary = dates[len(dates)//2]
    return boundary, len(dates)


def arrays(rows,variant):
    if variant not in NAMES[1:]:
        raise ValueError('Variante no registrada')
    return np.array([b if variant=='X8-A' else b+s for g,b,s in rows],float)


def labels(rows):
    return np.array([0 if h>a else 2 if h<a else 1
                     for g,_,_ in rows for h,a in [g['actual']['goles']]])


def poisson(train, evaluation):
    pool = [r[0] for r in train]
    test = [r[0] for r in evaluation]
    spec,_ = core.glm.design(pool,[])
    mat = core.matrix(pool,test,np.ones(len(test),bool),spec,'goles')
    rates = core.roll(mat,2*len(pool),180,3)
    j = np.arange(50)
    pm = np.exp(np.log(rates[:,:,None])*j-rates[:,:,None]-[math.lgamma(i+1) for i in j])
    if not np.allclose(pm.sum(2),1,rtol=0,atol=1e-12):
        raise ValueError('Masa Poisson incompleta')
    h,a = (pm/pm.sum(2,keepdims=True)).transpose(1,0,2)
    return np.column_stack(((h[:,1:]*a.cumsum(1)[:,:-1]).sum(1),(h*a).sum(1),
                            (a[:,1:]*h.cumsum(1)[:,:-1]).sum(1)))


def estimator(train, variant, depth, trees):
    if __version__ != '1.2.8':
        raise ValueError('Versión CatBoost inesperada')
    if any(g['y']!=2023 or warm(g) for g,_,_ in train):
        raise ValueError('Etiquetas fuera de ajuste')
    model = CatBoostClassifier(loss_function='MultiClass',iterations=trees,depth=depth,
        learning_rate=.04,l2_leaf_reg=5,random_seed=SEED,thread_count=1,task_type='CPU',
        bootstrap_type='No',random_strength=0,has_time=True,allow_writing_files=False,
        verbose=False,nan_mode='Min')
    model.fit(arrays(train,variant),labels(train))
    if list(model.classes_)!=[0,1,2]:
        raise ValueError('Orden de etiquetas')
    return model


def calibrated(raw,temp):
    v = np.exp((raw-raw.max(1,keepdims=True))/temp)
    return v/v.sum(1,keepdims=True)


def observation(p,y):
    if not np.isfinite(p).all() or not (p>0).all() or not np.allclose(p.sum(1),1,atol=1e-10,rtol=0):
        raise ValueError('1X2 inválido')
    rps = ((p-np.eye(3)[y]).cumsum(1)[:,:2]**2).mean(1)
    loss = -np.log(p[np.arange(len(y)),y])
    hit = (p.argmax(1)==y).astype(float)
    conf = p.max(1)
    bins = np.minimum((10*conf).astype(int),9)
    return np.column_stack([rps,loss,hit,(hit-conf)[:,None]*np.eye(10)[bins]])


def choose(train,dev,cut):
    if any(r[0]['y']!=2024 or r[0]['day']>=cut for r in dev):
        raise ValueError('Fuga hacia selección')
    ranking = []
    for v,depth,trees in itertools.product(NAMES[1:],(3,5),(100,250)):
        model = estimator(train,v,depth,trees)
        raw = model.predict(arrays(dev,v),prediction_type='RawFormulaVal',thread_count=1)
        for t in (.85,1.,1.15):
            rps,ll = observation(calibrated(raw,t),labels(dev)).mean(0)[:2]
            ranking.append(dict(model=v,depth=depth,trees=trees,T=t,rps=float(rps),logloss=float(ll)))
    return sorted(ranking,key=lambda r:(r['rps'],r['logloss'],r['depth'],r['trees'],
                                      round(abs(r['T']-1),2),r['T'],r['model']))


def save_csv(name,rows):
    with (HERE/name).open('w',newline='',encoding='utf8') as fp:
        w = csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def prepare():
    games = read_games()
    cut,n = partition(games)
    # La construcción de entradas de desarrollo termina antes del bloque de prueba.
    rows = features([g for g in games if g['day']<cut])
    train = [r for r in rows if r[0]['y']==2023]
    dev = [r for r in rows if r[0]['y']==2024]
    ranking = choose(train,dev,cut)
    best = [next(r for r in ranking if r['model']==v) for v in NAMES[1:]]
    decision = dict(first_test=str(cut),dates=n,n_train=len(train),n_dev=len(dev),
                    challenger=ranking[0]['model'],configs=best)
    with (HERE/'seleccion.json').open('x',encoding='utf8') as fp:
        json.dump(decision,fp,indent=2,ensure_ascii=False)
        fp.write('\n')
    save_csv('desarrollo.csv',ranking)
    print(decision)


if __name__=='__main__':
    prepare()
