"""Ampliación aislada del modelo X14. Reproduce las referencias antes de puntuar."""
from .indicadores import *
from ..x14.modelo import (Profiles, PESOS, mo, sp, cup_features, train_weighted, frozen_sample,
                          design, F, TARGETS, MAIN, r)
from ..x14.contexto import LG
from scipy.stats import spearmanr

class Extended(Profiles):
    def summary(self,g,team,lag,cut):
        fields=FORM if lag else NEW
        total=np.zeros((len(fields),2))
        den=np.zeros(len(fields))
        count=np.zeros(len(fields))
        for p,side in self.buckets.get((g['y']-lag,team),()):
            if p['day']>=g['day'] or p['day']>cut:continue
            if not lag and p['kind']=='L' and g['w'] and p['w']>=g['w']:continue
            for j,k in enumerate(fields):
                if k not in p['add']:continue
                w=PESOS[p['kind']]
                val=p['add'][k]
                total[j,0]+=w*val[side]
                total[j,1]+=w*val[1-side]
                count[j]+=1
                den[j]+=w
        return np.divide(total,den[:,None],out=np.full_like(total,np.nan),
                         where=count[:,None]>=(5 if lag else 2)).ravel()

def spatial(data):
    aliases={'Bayer Leverkusen':'bayer04leverkusen','Bayern Munich':'fcbayernmunchen'}
    sample=[g for g in data if g['y']==2023 and g['lg']=='GER']
    names={q[4:] for g in sample for q in (g['h'],g['a'])}
    def team(q):
        z=[s for s in names if s.endswith(aliases.get(q,norm(q)))]
        ensure(len(z)==1,q)
        return 'GER/'+z[0]
    games={key(g):g for g in sample}
    stats=defaultdict(list)
    frame_count=0
    src=read(PR/'directo.json')
    for m in src:
        g=games['GER',m['day'],team(m['home']),team(m['away'])]
        ensure(list(g['z']['goles'])==m['goals'],'Discrepancia de identidad')
        for s in [0,1]:
            frame_count+=m['complete'][s]
            metrics=[100*m['press'][s]/m['passing'][s],*m['position'][s]]
            for name,k,y in zip(('presiones_por_100_pases','altura_segundo','largo','ancho'),
                               ('intensidad','defensas','lineas','ancho_tiro'),metrics):
                if k in g['add'] and y is not None:stats[name,k].append((g['add'][k][s],y))
    out=[]
    for (name,k),rows0 in stats.items():
        x,y=zip(*rows0)
        out.append(dict(medida=name,indicador=k,equipos_partido=len(x),rho_spearman=spearmanr(x,y).statistic))
    dump(HERE/'contraste.csv',out)
    print(len(src),frame_count,out,flush=True)

def cohort(old):
    rows,_,_,_=frozen_sample()
    # Identidad por día, liga y vector V2 sellado. Verificar también los seis modelos X14.
    selected=[]
    for day,lg,v in zip(old['dias26'],old['ligas26'],old['v2']):
        ok=[p for p in rows if (p[0]['day'],p[0]['lg'])==(day,lg) and np.array_equal(p[3],v)]
        ensure(len(ok)==1,'Cohorte distinta')
        selected.append(ok[0])
    ensure(len(selected)==21 and len({key(p[0]) for p in selected})==21,'Cohorte')
    return selected

def train():
    cfg=read(BASE14/'congelado.json')
    file=PR/'emision.npz'
    ensure(not file.exists(),'Emisión congelada')
    ensure(digest(ORIGINAL/'prueba.npz')==cfg['sha256'] and digest(ORIGINAL/'datos.json')==cfg['contexto'],'X14 cambió')
    data=read(ORIGINAL/'datos.json')
    variables=read(PR/'variables.json')
    for g,a in zip(data,variables,strict=True):g['add']=a
    spatial(data)
    base,extended=Profiles(data),Extended(data)
    def features(g,cut=None):return np.concatenate((base.context(g,cut),extended.context(g,cut)),axis=-1)
    games=[g for g in data if g['kind']=='L' and g['y']<=2025]
    X,ys,y=mo.features(games)
    ext,U,uy=cup_features([g for g in data if g['y']<2025])
    train=ys<2025
    test=ys==2025
    old=np.load(ORIGINAL/'prueba.npz',allow_pickle=False)
    np.testing.assert_equal(y[test],old['real25'])
    np.testing.assert_array_equal([g['day'] for g in games if g['y']==2025],old['dias25'])
    ensure(max(g['day'] for g in games+ext if g['y']<2025)<min(old['dias25']),'Fecha de entrenamiento')
    rows0=cohort(old)
    Y=np.stack([row[1] for row in rows0])
    now=np.stack([features(g,cut) for g,_,cut,_,_ in rows0])
    history=np.stack([features(g) for g in games])
    cups=np.stack([features(g) for g in ext])
    output={}
    recent=old['v2'].copy()
    report=[]
    for j in TARGETS:
        name=F[j]
        ensure(digest(ORIGINAL/(name+'.txt'))==cfg['modelos'][name],'Modelo diferente')
        prev=sp.lgb.Booster(model_str=(ORIGINAL/(name+'.txt')).read_text(encoding='utf8'))
        for x,add,orig in [(Y,now,old['x14'][:,:,j]),(X[test],history[test],old['x14_'+name])]:
            np.testing.assert_allclose(sp.predict(prev,design(x,add[:,:,:52],j)),orig,rtol=0,atol=1e-12)
        good=train&np.isfinite(y[:,:,j]).all(1)
        valid=np.isfinite(uy[:,:,j]).all(1)
        weights=np.r_[np.ones(good.sum()),[mo.WEIGHT[g['kind']] for g,ok in zip(ext,valid) if ok]]
        model=train_weighted(np.concatenate([design(X[good],history[good],j),design(U[valid],cups[valid],j)]),
                             np.concatenate([y[good,:,j],uy[valid,:,j]]),j,weights)
        with (PR/(name+'.txt')).open('x',encoding='utf8',newline='\n') as s:s.write(model.model_to_string())
        output['x141_'+name]=sp.predict(model,design(X[test],history[test],j))
        recent[:,:,j]=sp.predict(model,design(Y,now,j))
        report.append(dict(objetivo=name,liga=good.sum(),copas=valid.sum(),columnas=model.num_feature(),
                         divisiones_nuevas=model.feature_importance()[91:].sum()))
    output['x141']=recent
    with file.open('xb') as s:np.savez(s,**output)
    dump(HERE/'ajuste.csv',report)
    dump(HERE/'perfiles.csv',[dict(grupo=tag,indicador=k,n=len(v),ambos=np.isfinite(v[:,:,52+2*i]).all(1).sum())
        for tag,v in [('25',history[test]),('26',now)] for i,k in enumerate(NEW+tuple('anterior_'+k for k in FORM))])
    save(HERE/'congelado.json',dict(utc=r.iso(r.now()),sha256=digest(file),origen=cfg['sha256'],
         huellas={p.name:digest(p) for p in [*HERE.glob('*.py'),HERE/'PROTOCOLO.md',PR/'variables.json',PR/'directo.json',
                         PR/'fixture_lineups.parquet',*PR.glob('*.txt')]}))
    print('Congelado',test.sum(),len(recent))
if __name__=='__main__':train()
