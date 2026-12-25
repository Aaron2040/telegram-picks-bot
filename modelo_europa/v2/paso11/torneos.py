"""Adaptación UEFA de laboratorio. Cada pronóstico prescinde de la tabla final."""
from base_empates import *
from datetime import date
from modelo_europa.previa_sim import reconcile
def ordinal(s):return date.fromisoformat(s[:10]).toordinal()
def prior_europe():
    hist=[]
    for lg,name in ue.codes.items():
        fixtures=[v for mo in ('202509','202510','202511','202512','202601')
            for v in ue.read(ue.SRC/'previa'/(name+'_'+mo+'.json'))['rows'] if v[3] is not None]
        assert len(fixtures)==(108 if lg=='conference' else 144)
        assert len(set(team for a in fixtures for team in a[2]))==36
        hist.extend([dict(id=id_,fecha=s[:10],ids=ids,goles=goals,liga=lg,jornada=0) for id_,s,ids,goals,_ in fixtures])
    return hist
def domestic_results(ms,all_games):
    out=defaultdict(list)
    # ID común para el histórico nacional 2025/26 y el torneo.
    for prefix in ('eng','esp','ita','fra','ger','bel','den','ned','tur','por'):
        for mo in ['2025'+str(i).zfill(2) for i in range(7,13)]+['20260'+str(i) for i in range(1,7)]:
            file=ue.SRC/'previa'/f'{prefix}.1_{mo}.json'
            if not file.exists():continue
            for id_,day,ids,goals,_ in ue.read(file)['rows']:
                if goals is None:continue
                for s,club in enumerate(ids):out[club].append((day[:10],*goals[::1-2*s]))
    current=league_history(ms)
    mapped={id_:national(name) for game in all_games for id_,name in zip(game['ids'],game['equipos'])}
    cover=0
    for id_,team in mapped.items():
        if team not in current:continue
        cover+=1
        out[id_].extend((d,float(a[0,0]),float(a[1,0])) for d,w,a in current[team])
    print('Enlace ligas',cover,'/',len(mapped))
    return {k:sorted(v) for k,v in out.items()},cover
def dom_rates(dom,team,day):
    old=[r for r in dom.get(team,[]) if r[0]<day][-10:]
    if not old:return np.zeros(2)
    w=2.**(-np.arange(len(old))[::-1]/6)
    return np.log((w@np.array([x[1:] for x in old])+7.5)/(1.5*(w.sum()+5)))
def fit(hist,day,dom):
    teams=sorted({x for g in hist for x in g['ids']})
    ix={k:i for i,k in enumerate(teams)};n=len(teams)
    def vector(g,asof,side):
        a,b=g['ids'][::1-2*side]
        row=np.zeros(6+2*n);row[:4]=[1,1-side,g['liga']=='europa',g['liga']=='conference']
        row[4]=dom_rates(dom,a,asof)[0];row[5]=dom_rates(dom,b,asof)[1]
        if a in ix:row[6+ix[a]]=1
        if b in ix:row[6+n+ix[b]]=1
        return row
    x=np.array([vector(g,g['fecha'],j) for g in hist for j in (0,1)])
    y=np.array([g['goles'] for g in hist],float)
    have=np.array([bool(g.get('stats')) for g in hist])
    if have.any():
        shots=np.array([np.array(g['stats'])[:,:2] for g in hist if g.get('stats')])
        quality=shots@(np.array([.25,.75])*y[have].sum()/np.maximum(shots.sum((0,1)),1))
        y[have]=.5*(y[have]+quality)
    y=y.ravel()
    w=np.repeat([2**(-(ordinal(day)-ordinal(g['fecha']))/365) for g in hist],2)
    pen=np.r_[0,0,8,8,18,18,np.full(2*n,7)]
    b=np.zeros(x.shape[1])
    for _ in range(25):
        mu=np.exp(x@b)
        step=np.linalg.solve((x.T*(w*mu))@x+np.diag(pen+1e-6),x.T@(w*(mu-y))+pen*b)
        b-=step
        if np.abs(step).max()<1e-7:break
    assert abs(step).max()<1e-6
    def predict(r):
        return np.exp(np.array([vector(r,day,j) for j in (0,1)])@b)
    return predict,dict(corte=day,clubes=teams,beta=b,n=len(hist))
def counts(earlier,r,goals):
    # Medias propias y concedidas suavizadas a la media del torneo con 5 observaciones de referencia.
    old=[s for s in earlier if s['liga']==r['liga'] and s.get('stats')]
    if not old:return None
    base=np.array([s['stats'] for s in old],float).mean(0)
    history=[np.array([s['stats'][::1-2*s['ids'].index(t)] for s in old if t in s['ids']],float).reshape(-1,2,10) for t in r['ids']]
    raw=np.array([(history[j][:,0].sum(0)+history[1-j][:,1].sum(0)+10*base[j])/(10+sum(map(len,history))) for j in (0,1)])
    possess=raw[:,9]*100/raw[:,9].sum()
    stats=reconcile(np.column_stack((goals,raw[:,:9])))
    return np.column_stack([stats,possess])
def train():
    ms,*_=data()
    d=ue.read(ue.OUT/'europa_completa.json')
    all_games=[g for v in d.values() for g in v['partidos']]
    prior=prior_europe()
    dom,linked=domestic_results(ms,all_games)
    cuts=defaultdict(list)
    for r in all_games:
        start=min(x['fecha'] for x in d[r['liga']]['partidos'] if x['jornada']==r['jornada'])
        cuts[min(FREEZE,start),r['liga'],r['jornada']].append(r)
    assert len(prior)==396
    models=[];rows=[]
    for (day,lg,week),target in sorted(cuts.items()):
        hist=prior+[r for r in all_games if r['goles'] is not None and r['fecha']<day and (lg!=r['liga'] or r['jornada']<week)]
        assert max(g['fecha'] for g in hist)<day
        predict,model=fit(hist,day,dom)
        model.update(liga=lg,jornada=week)
        models.append(model)
        for r in target:
            goals=predict(r)
            z=nv.output(goals)
            z['estimacion']=counts(hist,r,goals)
            z['hasta']=max(g['fecha'] for g in hist)
            z['corte']=day
            r['previa']=z
            f=r['goles']
            item=dict(torneo=ue.TITLES[lg],jornada=week,fecha_UTC=r['utc'],local=r['equipos'][0],visita=r['equipos'][1],
              goles_local=f[0] if f else None,goles_visita=f[1] if f else None,
              p1=z['probabilidad'][0],px=z['probabilidad'][1],p2=z['probabilidad'][2],
              top3=' / '.join(str(t['local'])+'-'+str(t['visita']) for t in z['marcadores'][:3]),corte_exclusivo=day)
            rows.append(item)
    metrics={}
    market=['Goles','Remates','A puerta','Córners','Faltas','Amarillas','Rojas','Fueras de juego','Bloqueados','Paradas','Posesión']
    for lg,games in [(k,t['partidos']) for k,t in d.items()]+[('conjunto',all_games)]:
        test=[g for g in games if g['goles'] and g['jornada']>=2]
        a=np.array([g['goles'] for g in test])
        y=np.sign(a[:,1]-a[:,0]).astype(int)+1
        p=np.array([g['previa']['probabilidad'] for g in test])
        best=np.array([[[t['local'],t['visita']] for t in g['previa']['marcadores'][:3]] for g in test])
        ok=(best==a[:,None,:]).all(2)
        real=np.array([np.column_stack([g['goles'],g['stats']]) for g in test])
        estim=np.array([g['previa']['estimacion'] for g in test])
        assert np.isfinite(real).all() and np.isfinite(estim).all()
        metrics[lg]=dict(n=len(test),top1=int(ok[:,0].sum()),top3=int(ok.any(1).sum()),signo=grade(y,p,p.argmax(1)),
             unos=int((best[:,0]==1).all(1).sum()),mae=np.abs(real-estim).mean((0,1)),exactos=(np.floor(real+.5)==np.floor(estim+.5)).sum((0,1)))
        print(lg,len(test),metrics[lg]['top1'],metrics[lg]['top3'],metrics[lg]['signo']['hits'])
    ue.dump('modelo_uefa.json',dict(modelos=models,vinculados=linked,anteriores=len(prior)))
    ue.dump('torneos.json',dict(copas=d,metricas=metrics,campos=market))
    ue.csvout('calendario.csv',rows)
    ue.csvout('estadisticas_uefa.csv',[dict(torneo=lg,categoria=m,equipos=v['n']*2,aciertos=v['exactos'][i],mae=v['mae'][i]) for lg,v in metrics.items() for i,m in enumerate(market)])
if __name__=='__main__':train()
