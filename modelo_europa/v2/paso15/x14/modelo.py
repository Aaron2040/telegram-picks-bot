"""X14, ajuste fijo sobre la misma muestra que los especialistas históricos."""
from .contexto import *
from ..x13.ampliacion.entrenar import mo,sp,cup_features,train_weighted
from ..x13c import seguimiento as c
from ..x13.datos import F
from .. import registro as r
import json
from datetime import date
MAIN=(4,7,9)
SECOND=(1,2,3)
TARGETS=MAIN+SECOND

class Profiles:
    def __init__(self,games):
        self.buckets=defaultdict(list)
        for g in games:
            for side,team in enumerate((g['h'],g['a'])):
                self.buckets[g['y'],team].append((g,side))
    def summary(self,g,team,lag,cut):
        fields=LAST if lag else CUR
        n=len(fields)*2
        denom=np.zeros(n)
        total=np.zeros(n)
        support=np.zeros(n)
        for p,side in self.buckets.get((g['y']-lag,team),()):
            if p['day']>=g['day'] or p['day']>cut:continue
            if not lag and p['kind']=='L' and g['w'] and p['w']>=g['w']:continue
            w=PESOS[p['kind']]
            for j,k in enumerate(fields):
                if k not in p['t']:continue
                for i in range(2):
                    at=2*j+i
                    total[at]+=w*p['t'][k][side^i]
                    denom[at]+=w
                    support[at]+=1
        return np.divide(total,denom,out=np.full(n,np.nan),where=support>=(5 if lag else 2))
    def context(self,g,cut=None):
        cut=cut or g['day']
        a,b=[np.concatenate([self.summary(g,t,l,cut) for l in (0,1)]) for t in (g['h'],g['a'])]
        return np.stack((np.r_[a,b],np.r_[b,a]))

def frozen_sample():
    # Ningún resultado interviene en la proyección. Se separan etiquetas de evaluación.
    cache=read(c.source()/'finales_sellados.json')
    book=c.book_from_source()
    home=OLD/'x13c'
    used=c.audit(home,book,read(home/'reserva.json'))
    models=c.verify(home)
    snap=c.published()
    current=read(snap/'temporada_2627.json')
    extra=read(snap/'v2.json')['extras']
    now=r.now()
    inputs=c.season_data(current['games']+current['historial'],extra,now)
    ids=[]
    results=[]
    reg=set()
    for i in sorted(cache):
        end=cache[i]
        b=book[i]
        start=r.parse(b['inicio'])
        if b['partido'][1]<='2026-12-22':continue
        ensure(end['event'] and end['event'] not in reg and r.parse(end['start'])==start and
               r.parse(b['emitido'])<=r.parse(b['V2_cal']['emitido'])<start<r.parse(end['checked'])<=now,
               'Sello o final no conciliado')
        ensure(b['V2']['version']=='V2-combinada-paso14' and b['V2_cal']['version']=='V2-T080','Cambio V2')
        reg.add(end['event'])
        k=c.identity(dict(zip(('liga','fecha','jornada','local','visita'),b['partido'])))
        until=b['V2']['hasta']
        ensure(until<k[0] and until<=b['emitido'][:10],'Corte inválido')
        g=dict(y=2026,day=k[0],lg=k[1],w=k[2],h=k[3],a=k[4],kind='L')
        X,last,n=c.inputs(inputs,k,until)
        ids.append((g,X,until,b['V2']['estimacion'],used.get(i,{}).get('X13')))
        results.append(end['stats'])
    ensure(ids and len(ids)==len({keys(t[0]) for t in ids}),'Muestra no válida')
    return ids,np.asarray(results,float),models,r.iso(now)

def design(x,t,j):
    return np.concatenate([x[:,:,j],t],axis=-1)

def train():
    path=PR/'prueba.npz'
    ensure(not path.exists(),'Ya hay una emisión congelada')
    data=read(PR/'datos.json')
    games=[g for g in data if g['kind']=='L' and g['y']<=2025]
    ensure(len(games)==16104,'Panel distinto')
    profile=Profiles(data)
    X,ys,y=mo.features(games)
    ext,U,uy=cup_features([g for g in data if g['y']<2025])
    ensure(max(g['day'] for g in ext)<min(g['day'] for g in games if g['y']==2025),'Fuga de copa')
    T=np.stack([profile.context(g) for g in games])
    tx=np.stack([profile.context(g) for g in ext])
    prior=ys<2025
    test=ys==2025
    historical=[g for g in games if g['y']==2025]
    ensure(max(g['day'] for g in games if g['y']<2025)<min(g['day'] for g in historical),'Fuga temporal')
    rows,actual,pack,stamp=frozen_sample()
    live=[row[0] for row in rows]
    Y=np.stack([row[1] for row in rows])
    ty=np.stack([profile.context(g,cut) for g,_,cut,_,_ in rows])
    v=np.array([row[3] for row in rows],float)
    challenger=v.copy()
    original=v.copy()
    originals=np.array([row[-1] is not None for row in rows])
    output=dict(real25=y[test],real26=actual,v2=v,emitidos=originals)
    for label,gs in [('25',historical),('26',live)]:
        output['dias'+label]=np.array([g['day'] for g in gs])
        output['ligas'+label]=np.array([g['lg'] for g in gs])
    counts=[]
    with np.load(HF/'predicciones.npz',allow_pickle=False) as frozen:
        for j in TARGETS:
            name=F[j]
            good=prior&np.isfinite(y[:,:,j]).all(1)
            valid=np.isfinite(uy[:,:,j]).all(1)
            weights=np.r_[np.ones(good.sum()),[mo.WEIGHT[g['kind']] for g,ok in zip(ext,valid) if ok]]
            x=np.concatenate([design(X[good],T[good],j),design(U[valid],tx[valid],j)])
            out=np.concatenate([y[good,:,j],uy[valid,:,j]])
            ensure(len(weights)==len(x)==len(out) and ys[good].max()==2024,'Muestra de ajuste')
            model=train_weighted(x,out,j,weights)
            with (PR/(name+'.txt')).open('x',encoding='utf8') as stream:stream.write(model.model_to_string())
            output['x14_'+name]=sp.predict(model,design(X[test],T[test],j))
            output['lc_'+name]=frozen[name+'_LC']
            challenger[:,:,j]=sp.predict(model,design(Y,ty,j))
            if j in MAIN:
                model13=sp.lgb.Booster(model_str=pack['modelos'][name])
                np.testing.assert_allclose(sp.predict(model13,X[test,:,j]),output['lc_'+name],atol=1.e-12,rtol=0)
                original[:,:,j]=sp.predict(model13,Y[:,:,j])
            counts.append(dict(objetivo=name,liga=int(good.sum()),copas_uefa=int(valid.sum()),
                   columnas_base=X.shape[-1],columnas_extra=T.shape[-1],uso_extra=int(model.feature_importance()[X.shape[-1]:].sum())))
            print(counts[-1],flush=True)
    for idx in np.flatnonzero(originals):original[idx]=rows[idx][-1]
    output.update(x13=original,x14=challenger)
    for j in set(range(v.shape[2]))-set(TARGETS):np.testing.assert_array_equal(v[:,:,j],challenger[:,:,j])
    with path.open('xb') as file:np.savez(file,**output)
    dump(HERE/'ajuste.csv',counts)
    fields=[]
    for split,values in [('2025/26',T[test]),('posteriores',ty)]:
        for i,k in enumerate(CUR+LAST):
            fields.append(dict(corte=split,campo=k,casos=len(values),
                               con_dos_perfiles=int(np.isfinite(values[:,:,i*2]).all(1).sum())))
    dump(HERE/'perfiles.csv',fields)
    save(HERE/'congelado.json',dict(utc_muestra=stamp,utc_cierre=r.iso(r.now()),sha256=digest(path),
          modelos={F[j]:digest(PR/(F[j]+'.txt')) for j in TARGETS},contexto=digest(PR/'datos.json'),
          fuentes={p.name:digest(p) for p in HERE.iterdir() if p.name in ('contexto.py','modelo.py','PROTOCOLO.md')},
          casos=len(live),con_sello_x13=int(originals.sum())))
    print('Congelado',len(historical),len(live),int(originals.sum()))
if __name__=='__main__':train()
