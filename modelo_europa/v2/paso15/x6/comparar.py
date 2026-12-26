"""Comparación exclusivamente descriptiva a partir del par de configuraciones congeladas."""
import csv
import numpy as np
from . import motor as m
from .motor import HERE, r, FIELDS, json

def baseline(key,tag,g,v,extras=None):
    model=g['movil'] if tag=='H' else v
    assert model['hasta']<key[0] and m.identity(g)==m.identity(v)==key
    x=np.full((2,len(FIELDS)),np.nan)
    x[:,:10]=np.array(model.get('medias',model['estimacion']))[:,:10]
    if tag=='V2' and extras:
        assert m.identity(extras)==key
        for i,k in enumerate(('posesion','bandas'),10):
            val=extras.get(k,{}).get('previsto')
            if val is not None:x[:,i]=val
    p=np.asarray(model['probabilidad'])
    if tag=='V2':
        p=p**1.25
        p=p/p.sum()
    return p,np.array([[z['local'],z['visita']] for z in model['marcadores'][:3]]),x

def metrics(pred,y):
    p,top,x=pred
    assert p.shape==(3,) and np.isclose(sum(p),1) and top.shape==(3,2)
    actual=int(1-np.sign(y[0,0]-y[1,0]))
    hits=(top==y[:,0]).all(1)
    score=np.square(np.cumsum(p-np.eye(3)[actual])[:2]).mean()
    mae=np.abs(x-y).mean(axis=0)
    return np.r_[np.argmax(p)==actual,hits[0],hits.any(),-np.log(p[actual]),score,mae]

def blocks(dates,B=2000):
    days,idx=np.unique(dates,return_inverse=True)
    return np.random.default_rng(61226).multinomial(len(days),np.ones(len(days))/len(days),size=B),idx

def compare(data):
    result=[]
    labels=['1X2','principal','top3','logloss','RPS']+['MAE_'+f for f in FIELDS]
    for group in ['Total',*r.FOLDERS]:
        keys=[k for k in data if group in ('Total',k[1])]
        w,idx=blocks([k[0] for k in keys])
        for model in ['V2','H']:
            values=np.stack([data[k][model] for k in keys])
            for j,metric in enumerate(labels):
                a,b=values[:,:,j].T
                ok=np.isfinite(a)&np.isfinite(b)
                row=[group,model,metric,int(ok.sum())]
                if not ok.any():
                    result.append(row+['ND']*6)
                    continue
                freq=np.bincount(idx[ok],minlength=w.shape[1])
                dif=(b-a)[ok]
                base=w@freq
                z=w@np.bincount(idx[ok],weights=dif,minlength=len(freq))
                lo,hi=np.quantile(z[base>0]/base[base>0],[.025,.975])
                result.append(row+[a[ok].mean(),b[ok].mean(),dif.mean(),lo,hi,int(ok.sum()-np.count_nonzero(dif))])
    return result

def evaluate():
    cfg=m.frozen()
    history,targets=m.read(2026)
    assert len(targets)==1320
    forecasts=m.forecast(history,targets,2026,sorted(set(cfg.values())))
    source=json.loads(r.BASE.read_bytes())
    games={m.identity(g):g for g in source['games']+source['historial'] if g['real'] and g['jornada']>=2}
    archive=json.loads(r.V2.read_bytes())
    panel=archive['juegos']
    assert games.keys()==targets.keys()
    pairs={}
    for key,y in targets.items():
        g=games[key]
        assert np.array_equal([s[0] for s in g['real']],y[:,0])
        pairs[key]={}
        for t in cfg:
            entry=forecasts[cfg[t]][key]
            assert entry['hasta']<key[0]
            pairs[key][t]=[metrics(pr,y) for pr in (baseline(key,t,g,panel[g['key']],archive['extras'].get(g['key'])),entry[t])]
    results=compare(pairs)
    with (HERE/'comparacion.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['liga','familia','metrica','partidos_pareados','referencia','x6','delta','ic025','ic975','iguales'])
        w.writerows(results)
    for row in results:
        if row[0]=='Total' and row[2] in ['1X2','principal','top3','logloss','RPS']:
            print(row[1],row[2],*[round(v,5) for v in row[4:9]])

STATUS = 'sin historial 2025/26'

def seal():
    print('X6.1 retirado de nuevas emisiones:', STATUS)
    return 0

if __name__=='__main__':
    import sys
    if '--sellar' in sys.argv:seal()
    else:evaluate()
