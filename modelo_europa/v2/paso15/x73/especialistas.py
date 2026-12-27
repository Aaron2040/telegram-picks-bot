"""Especialistas X7.3 aislados. Solo el entrenamiento necesita las dependencias privadas."""
from pathlib import Path
import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
import numpy as np
import lightgbm as lgb
from scipy.optimize import minimize_scalar
from scipy.special import gammaln
from ..x6 import motor as source

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parent/'privado'/'control-x73'
FIELDS = source.FIELDS
HIST = (1,2,3,4,5,10)
ROLL = (7,8,9,11)
COUNTS = (1,2,3,4,5,7,8,9,11)
CORE = (0,1,2,3,4,7,8,9,10)
CFG = dict(learning_rate=.05, num_leaves=9, lambda_l2=8., seed=2627, verbosity=-1,
           num_threads=1, deterministic=True, force_col_wise=True, feature_pre_filter=False)


def check(value, msg):
    if not value:
        raise ValueError(msg)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    with path.open('x',encoding='utf8',newline='\n') as out:
        json.dump(data,out,indent=2,ensure_ascii=False,allow_nan=False)
        out.write('\n')


def write(path, rows):
    with path.open('x',encoding='utf8',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def games():
    leagues, truth = source.read(2026)
    db = {}
    for liga, rows in leagues.items():
        for day, week, clubs, values, cup, when in rows:
            if cup:
                continue
            year=int(when[:4])-(int(when[5:7])<7)
            key=(when,liga,week,*clubs)
            check(year in (2023,2024,2026) and key not in db and day==source.day(when),'Fecha o clave')
            check(year!=2026 or 1<=week and when<='2026-12-22','Jornada o fecha incorrecta')
            db[key]=(year, values)
    keys=sorted(db)
    check(len(truth)==1320 and {k for k in keys if k[2]>=2}==truth.keys(),'Cohorte incompleta')
    return keys, np.array([db[k][0] for k in keys]), np.stack([db[k][1] for k in keys])


def average(x):
    n=np.isfinite(x).sum(axis=0)
    return np.divide(np.nansum(x,axis=0),n,out=np.full(np.shape(n),np.nan),where=n>0)


def profile(memory, day, league):
    games = np.array([g[1] for g in memory],float).reshape(-1,2,len(FIELDS))
    n=np.isfinite(games).sum(axis=0)
    center=np.broadcast_to(league,(2,len(FIELDS)))
    smooth=(np.nansum(games,axis=0)+5*center)/(n+5)
    recent=average(games[-5:])
    rest=(day-memory[-1][0]) if memory else np.nan
    return smooth,recent,rest,n


def features(keys, years, y):
    # Estadísticas rotadas [propio, contrario]. No se comparte memoria entre campañas.
    leagues=sorted({k[1] for k in keys})
    prior=defaultdict(list)
    out=[]
    cuts=[]
    for i,(when,lg,week,a,b) in enumerate(keys):
        day=source.day(when)
        ref=prior[years[i],lg]
        ids=[j for j in ref if keys[j][0]<when and (not week or keys[j][2]<week)]
        past=y[ids]
        means=average(past.reshape(-1,len(FIELDS)))
        by_side=average(past)
        teams={a:[],b:[]}
        for j in ids:
            game=keys[j]
            for side,team in enumerate(game[3:]):
                if team in teams:
                    teams[team].append((source.day(game[0]),y[j,::1 if side==0 else -1]))
        prof=[profile(teams[t],day,means) for t in [a,b]]
        match=[]
        for side in (0,1):
            left,form,days,n=prof[side]
            right,opp,rest,m=prof[1-side]
            pair=(left[0]+right[1])*.5
            match.append(np.column_stack([np.tile(
                [float(side==0),days,rest,len(ids),*[float(lg==z) for z in leagues]],
                (len(FIELDS),1)),means,by_side[side],left.T,right.T,form.T,opp.T,
                pair,n[0],m[1],np.tile(np.r_[left[0,:5],right[0,:5],left[0,10],right[0,10]],
                                       (len(FIELDS),1))]))
        cuts.append((keys[ids[-1]][0] if ids else '',max([keys[j][2] for j in ids],default=0)))
        out.append(match)
        ref.append(i)
    return np.asarray(out),cuts


def nll(y, mu, alpha=0.):
    y=np.asarray(y,float)
    mu=np.maximum(np.asarray(mu,float),1e-15)
    if alpha<=1e-7:
        result=mu-y*np.log(mu)+gammaln(y+1)
    else:
        size=1./alpha
        result=(gammaln(y+1)+gammaln(size)-gammaln(y+size)
                +(size+y)*np.log1p(alpha*mu)-y*np.log(alpha*mu))
    return np.minimum(result,-math.log(1e-15))


def dispersion(y, mu):
    def loss(a):
        return float(nll(y,mu,a).mean())
    optimum=minimize_scalar(loss,bounds=(1e-6,2.),method='bounded',options={'xatol':1e-6})
    check(optimum.success,'Dispersión sin convergencia')
    return float(min((0.,optimum.x,2.),key=loss))


def train(X,y,j):
    check(np.isfinite(y).all() and (y>=0).all(),'Etiqueta no válida')
    params=dict(CFG,objective='regression' if j==10 else 'poisson',
                min_data_in_leaf=10 if y.size<400 else 25)
    samples=lgb.Dataset(X.reshape(y.size,-1),label=y.ravel(),free_raw_data=True)
    return lgb.train(params, samples, num_boost_round=70)


def predict(model, x):
    result=model.predict(x.reshape(-1,x.shape[-1]),num_threads=1).reshape(len(x),2)
    check(np.isfinite(result).all(),'Predicción no finita')
    return np.maximum(result,1e-8)


def mature(X,y,j,years,store):
    ok=np.isfinite(y[:,:,j]).all(1)
    a=(years==2023)&ok
    b=(years==2024)&ok
    first=train(X[a,:,j],y[a,:,j],j)
    alpha=None if j==10 else dispersion(y[b,:,j],predict(first,X[b,:,j]))
    model=train(X[a|b,:,j],y[a|b,:,j],j)
    model.save_model(str(store))
    return dict(ajuste=int(a.sum()),calibracion=int(b.sum()),final=int((a|b).sum()),
                alpha=alpha,sha256=digest(store),arboles=model.num_trees())


def fit():
    check(lgb.__version__=='4.6.0','Otra versión de LightGBM')
    folder=PRIVATE/'historicos'
    folder.mkdir(parents=True,exist_ok=False)
    keys,years,y=games()
    hist=years<2026
    keys=[k for k,ok in zip(keys,hist) if ok]
    X,cuts=features(keys,years[hist],y[hist])
    check(all(d<k[0] for k,(d,w) in zip(keys,cuts)),'Fuga histórica')
    records={FIELDS[j]:mature(X,y[hist],j,years[hist],folder/(FIELDS[j]+'.txt')) for j in HIST}
    record=dict(utc=datetime.now(timezone.utc).isoformat(),lightgbm=lgb.__version__,
                especialistas=records,huellas={f:digest(HERE/f) for f in
                ['especialistas.py','experimentos.md']})
    save(HERE/'ajuste.json',record)
    for k,v in records.items():
        print(k,v['final'],v['alpha'])


if __name__=='__main__':
    fit()
