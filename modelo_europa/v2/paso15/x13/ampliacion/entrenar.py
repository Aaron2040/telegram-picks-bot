"""Retrospectiva privada. Ajustes nuevos separados de los sellos y de la app."""
from .fuentes import A,HERE
from .. import motor as mo
from .. import ajuste as ax
from .. import seleccion as val
from ..datos import F,LG,read,np,keys,ensure,defaultdict,Counter,save,dump,digest
from ..motor import sp
from pathlib import Path
from itertools import groupby

J=(1,2,3,4,5,7,8,9,10)
ROLL=(7,8,9)
YEAR=2025

def cup_features(games):
    # Misma columna para cada covariable que en X7.3. El historial de cada
    # equipo viene de su liga de origen, incluso si el rival juega en otra.
    seen=defaultdict(list)
    teams=defaultdict(list)
    raw=mo.arrays(games)
    rows=[]
    x=[]
    indices=[]
    leagues=sorted(LG)
    for i,g in enumerate(games):
        lg,y,day=g['lg'],g['y'],g['day']
        if g['kind']=='L':
            seen[lg,y].append(i)
            for j,t in enumerate((g['h'],g['a'])):
                teams[y,t].append((i,raw[i,::1 if j==0 else -1]))
            continue
        prof=[]
        for team in [g['h'],g['a']]:
            code=team[:3]
            ids=[z for z in seen[code,y] if games[z]['day']<day]
            memory=[(mo.ordinal(games[z]['day']),arr) for z,arr in teams[y,team] if games[z]['day']<day]
            if not memory:break
            ensure(max(games[z]['day'] for z in ids)<day,'Fuga de copa')
            past=raw[ids]
            mean=sp.average(past.reshape(-1,len(sp.FIELDS)))
            prof.append((code,len(ids),mean,sp.average(past),*sp.profile(memory,mo.ordinal(day),mean)))
        if len(prof)<2:continue
        pair=[]
        for side in [0,1]:
            code,total,mean,bs,left,form,days,n=prof[side]
            right,opp,rest,m=prof[1-side][4:]
            pair.append(np.column_stack([np.tile([float(side==0),days,rest,total,*[float(code==z) for z in leagues]],
                                (len(sp.FIELDS),1)),mean,bs[side],left.T,right.T,form.T,opp.T,
                                (left[0]+right[1])*.5,n[0],m[1],np.tile(np.r_[left[0,:5],right[0,:5],left[0,10],right[0,10]],
                                (len(sp.FIELDS),1))]))
        x.append(pair)
        rows.append(g)
        indices.append(i)
    return rows,np.array(x),raw[indices]

def train_weighted(x,y,j,w):
    ensure(np.isfinite(y).all() and (y>=0).all(),'Etiqueta no válida')
    params=dict(sp.CFG,objective='regression' if j==10 else 'poisson',min_data_in_leaf=10 if y.size<400 else 25)
    samples=sp.lgb.Dataset(x.reshape(y.size,-1),label=y.ravel(),weight=np.repeat(w,2),free_raw_data=True)
    return sp.lgb.train(params,samples,num_boost_round=70)

def rolling(x,y,j,test):
    dates=np.array([g['day'] for g in test])
    ok=np.isfinite(y[:,:,j]).all(1)
    out=np.full((len(test),2),np.nan)
    for day in np.unique(dates):
        train=ok&(dates<day)
        if train.sum()<100:continue
        ensure(max(dates[train])<day,'Fuga de referencia')
        model=sp.train(x[train,:,j],y[train,:,j],j)
        out[dates==day]=sp.predict(model,x[dates==day,:,j])
    return out

def normalize(p,j):return p*100/p.sum(1,keepdims=True) if j==10 else p

def load_original(year,section,games,spec):
    path=ax.location(year,val.SECTIONS[section],spec)
    if path.exists():return val.forecast(year,games,val.SECTIONS[section],spec)[0]
    base=ax.universe(year)
    if section=='X8B_1X2':return mo.cat(mo.select(base,year,spec),year)[0]
    return mo.stat(mo.features([g for g in base if g['kind']=='L']),year,spec,F.index(section))[0]

def train():
    dest=A/'predicciones.npz'
    ensure(not dest.exists(),'Ya preparado')
    chosen=read(val.HERE/'eleccion.json')
    def recipe(f):return chosen[f]['variants'][chosen[f]['winner']]
    data=read(A/'union.json')
    games=[g for g in data if g['kind']=='L']
    test=ax.cohort(games,YEAR)
    original=ax.universe(YEAR)
    oldtest=ax.cohort(original,YEAR)
    ensure(list(map(keys,test))==list(map(keys,oldtest)),'Orden de muestra')
    ensure(all(g['day']<test[0]['day'] for g in data if g['y']<YEAR),'Corte anual')
    X,years,y=mo.features(games)
    extra,U,uy=cup_features([g for g in data if g['y']<YEAR])
    kinds=np.array([g['kind'] for g in extra])
    current=years==YEAR
    results={}
    amounts=[]
    for j in J:
        target=F[j]
        reference=(rolling(X[current],y[current],j,test) if j in ROLL
                   else load_original(YEAR,target,oldtest,recipe(target)))
        train=(years<YEAR)&np.isfinite(y[:,:,j]).all(1)
        ensure(years[train].max()<YEAR,'Fuga de etiquetas')
        a,b=X[train,:,j],y[train,:,j]
        valid=np.isfinite(uy[:,:,j]).all(1)
        counts=Counter(kinds[valid])
        ensure(min(counts['C'],counts['U'])>=100,'Muestra insuficiente')
        weights=np.r_[np.ones(len(b)),[mo.WEIGHT[k] for k in kinds[valid]]]
        joined=train_weighted(np.concatenate((a,U[valid,:,j])),np.concatenate((b,uy[valid,:,j])),j,weights)
        plain=sp.train(a,b,j)
        results[target+'_R']=reference
        results[target+'_L']=normalize(sp.predict(plain,X[current,:,j]),j)
        results[target+'_LC']=normalize(sp.predict(joined,X[current,:,j]),j)
        amounts.append(dict(campo=target,liga=len(b),UEFA=counts['U'],copa=counts['C']))
        print(target,len(b),counts,flush=True)
    # Cambia exclusivamente la disponibilidad de remates al arco. Las filas de
    # copas y el resto de su información son las mismas que en la receta C.
    spec=recipe('X8B_1X2')
    results['X8B_1X2_R']=load_original(YEAR,'X8B_1X2',oldtest,spec)
    by={keys(g):g for g in games}
    for g in original:
        if g['kind']=='L' and 'arco' not in g['z'] and 'arco' in by[keys(g)]['z']:
            g['z']['arco']=by[keys(g)]['z']['arco']
    results['X8B_1X2_L']=mo.cat(mo.select(original,YEAR,spec),YEAR)[0]
    dump(HERE/'entrenamiento.csv',amounts)
    with dest.open('xb') as fo:np.savez(fo,**results)
    print('Pronósticos privados congelados',len(test),digest(dest))
if __name__=='__main__':train()
