"""Ajuste independiente por corte y por modelo. No escribe en el panel ni en seguimiento."""
from ajuste_conjunto import *
LEVELS=['conjunto','fuerza','forma']
CONFIGS=[(l,p) for l in range(3) for p in [80,320,1280,5120]]
def rank(mat):
    return np.argsort(-mat,axis=1,kind='stable')[:,:3]
def fit_all(records,tag):
    n=sum(r['y'] is not None for r in records)
    assert all(r['y'] is not None for r in records[:n]) and n in (1320,270)
    base=[g[tag] for g in records]
    mu=np.array([q['estimacion'] for q in base])[:,:,0]
    ft=np.array([r['x'] for r in records])
    scores=np.array([r['y'] for r in records[:n]],int)
    t=scores[:,0]*SIZE+scores[:,1]
    assert scores.min()>=0 and scores.max()<SIZE
    p0=distribution(mu,tag=='H')
    pr0=np.array([r['probabilidad'] for r in base])
    top0=np.array([[s['local']*SIZE+s['visita'] for s in r['marcadores'][:3]] for r in base])
    if tag!='H':
        assert np.array_equal(top0,rank(p0)) and np.allclose(pr0,p0@SIGN)
    else:
        assert np.max(abs(pr0-p0@SIGN))<.006
    l0=np.log(p0)
    # Los lotes europeos agrupan las mismas jornadas de todos los torneos.
    # Si una competición va adelantada, se excluye además toda observación posterior al primer corte del lote.
    phase=np.array([r['wk'] if tag=='EU' else int(r['cut'][5:7]) for r in records])
    phase[n:]=99
    batches=sorted(set(phase))
    all_bets={}
    report={}
    for x,pen in CONFIGS:
        key=LEVELS[x]+'-'+str(pen)
        features,cols=design(ft,mu,x)
        pred=p0.copy()
        models=[]
        for period in batches:
            idx=np.flatnonzero(phase==period)
            cut=min(records[i]['cut'] for i in idx)
            tr=np.array([i for i in range(n) if phase[i]<period and records[i]['d']<cut],int)
            if len(tr)<40:continue
            assert max(records[i]['d'] for i in tr)<cut and np.intersect1d(tr,idx).size==0
            beta=fit(l0[tr],features[tr],t[tr],pen)
            pred[idx]=apply(l0[idx],features[idx],beta)
            models.append(dict(bloque=period,corte=cut,ultimo=max(records[i]['d'] for i in tr),n=len(tr),beta=beta))
        assert np.isfinite(pred).all() and np.allclose(pred.sum(1),1)
        top=rank(pred);prob=pred@SIGN
        cold=phase==batches[0]
        top[cold]=top0[cold];prob[cold]=pr0[cold]
        all_bets[key]=dict(top=top,prob=prob,mass=pred[np.arange(n),t],xx=pred[:,SIZE+1],expected=pred@np.column_stack((L,R)))
        report[key]=dict(columnas=cols,cortes=models)
        print(tag,key,'ok',flush=True)
    all_bets['base']=dict(top=top0,prob=pr0,mass=p0[np.arange(n),t],xx=p0[:,SIZE+1],expected=mu)
    dump(tag+'_parametros.json',report)
    # Este fichero es derivado. La evaluación carga únicamente arrays numéricos.
    np.savez_compressed(OUT/(tag+'_pronosticos.npz'),phase=phase,t=t,dates=np.array([r['d'] for r in records]),leagues=np.array([r['lg'] for r in records]),wk=np.array([r['wk'] for r in records]),
      **{k+'_'+field:arr for k,obj in all_bets.items() for field,arr in obj.items()})
def run():
    ms,g,n,s,v,h=data()
    dom,eu=build(ms,g,v,h)
    for label,cohort in [('ligas',dom),('uefa',eu)]:
        dump('calendario_'+label+'.json',[{k:r[k] for k in ('id','d','lg','wk','names','cut','y')} for r in cohort])
    for tag,arr in [('H',dom),('V2',dom),('EU',eu)]:
        fit_all(arr,tag)
if __name__=='__main__':run()
