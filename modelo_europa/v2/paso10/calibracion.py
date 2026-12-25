"""Análisis exploratorio posterior al diagnóstico. Nunca se promueve al panel."""
from entrenar_v2 import *
from medir_siete import count_metrics
def calibracion():
    ms,gs,n,p,rows,hyb=data()
    g=gs[:n]
    prior=nv.read(OUT/'retrospectivo.json')
    y=np.array([m.panel['real'] for m in g],float)
    v=np.array([r['estimacion'] for r in rows])
    # Aislar la calibración de los conteos y conservar intactos los goles V2.
    stats=np.array([prior[m.panel['key']]['estimacion'] for m in g])
    stats[:,:,0]=v[:n,:,0]
    stats=np.array([reconcile(q) for q in stats])
    assert np.array_equal(stats[:,:,0],v[:n,:,0])
    counts=np.stack([count_metrics(y,r) for r in (v[:n],stats)])
    # Seis familias de marcadores. Regularizar la razón observado/esperado hacia 1.
    # Fuerza fija equivalente a 400 partidos con las frecuencias predichas.
    size=48
    x,z=np.indices((size,size))
    cat=np.select([(x==0)&(z==0),(x==1)&(z==0),(x==0)&(z==1),(x==1)&(z==1),x==z],[0,1,2,3,4],default=5)
    def joint(a):
        lp=np.arange(size)*np.log(a[:,None])-a[:,None]-np.array([math.lgamma(t+1) for t in range(size)])
        return np.exp(lp[0,:,None]+lp[1,None,:])
    masses=np.stack([joint(r[:,0]) for r in v])
    assert np.max(abs(masses.sum((1,2))-1))<1e-12
    forecasts=np.stack([np.bincount(cat.ravel(),weights=d.ravel()) for d in masses])
    truth=np.array([cat[m.score] for m in g])
    month=np.array([m.day[:7] for m in g])
    a=[];b=[];picks=[];cal=[];future={}
    for cut in [*sorted(set(month)),'siguiente']:
        before=month<cut
        ids=np.where(month==cut)[0] if cut!='siguiente' else np.arange(n,len(gs))
        if before.any():
            prior_n=400.0
            obs=np.bincount(truth[before],minlength=6)
            exp=forecasts[:n][before].sum(0)
            weight=(obs+prior_n*exp/before.sum())/(exp+prior_n*exp/before.sum())
        else:weight=np.ones(6)
        cal.append(dict(corte=cut,n=int(before.sum()),pesos=weight))
        for i in ids:
            m=gs[i]
            mat=masses[i]*weight[cat]
            mat/=mat.sum()
            proba=nv.output.__globals__['outcome'](mat)
            top=nv.output.__globals__['top'](mat)
            if i>=n:
                future[m.panel['key']]=dict(fecha=m.day,liga=m.league,probabilidad=proba,marcadores=top)
                continue
            r=rows[i]
            a.append(nv.ev.grade(m,r['probabilidad'],r['marcadores'],masses[i][m.score]))
            b.append(nv.ev.grade(m,proba,top,mat[m.score]))
            picks.append([int(np.argmax(proba)),int(m.score[0]==m.score[1]),top[0]['local']==top[0]['visita']==1])
    a,b,picks=np.array(a),np.array(b),np.array(picks)
    assert np.allclose(a[:,3:6].sum(0),[125,370,721])
    obj={'calibracion':cal,'resultados':{}}
    for label,mask in [('J2+',month!=''),('diciembre',month=='2026-12')]:
        v0,v1=counts[:,mask]
        dates,di=np.unique([m.day for i,m in enumerate(g) if mask[i]],return_inverse=True)
        num=len(dates)
        w=np.random.default_rng(20261222).multinomial(num,np.full(num,1/num),size=5000)[:,di].astype(float)
        w/=w.sum(1,keepdims=True)
        diff=np.column_stack([(b-a)[mask],2*(v1-v0)[:,:10].sum(1), (v1-v0)[:,20:30].sum(1)])
        ci=np.percentile(w@diff,[2.5,97.5],axis=0)
        sel=picks[mask]
        s=dict(n=int(mask.sum()),k=b[mask,3:6].sum(0).astype(int),metrics=b[mask].mean(0),
               empates=int((sel[:,0]==1).sum()),empates_bien=int(((sel[:,0]==1)&(sel[:,1]==1)).sum()),
               unos=int(sel[:,2].sum()),pares=np.vstack([diff.mean(0),ci]).T,
               hits=np.rint(2*v1[:,:10].sum(0)).astype(int),total=v1[:,20:30].sum(0).astype(int),
               mae=v1[:,10:20].mean(0),mae_total=v1[:,30:40].mean(0))
        obj['resultados'][label]=s
        print(label,s['k'],s['empates'],s['empates_bien'],s['unos'],np.round(s['metrics'][:3],5),s['hits'].sum(),s['total'].sum())
    dump('calibracion.json',obj)
    dump('calibracion_programados.json',future)
    # Candidato con la V2 intacta en marcadores y ajuste solo sobre las estadísticas.
    factor=nv.read(OUT/'modelo.json')['seleccion'][-1]['factores']
    dump('v2_estadisticas_programados.json',{m.panel['key']:dict(
        liga=m.league,fecha=m.day,jornada=m.week,probabilidad=rows[i]['probabilidad'],
        marcadores=rows[i]['marcadores'],estimacion=reconcile(v[i]*factor),corte=rows[i]['corte'])
        for i,m in enumerate(gs) if i>=n})
if __name__=='__main__':calibracion()
