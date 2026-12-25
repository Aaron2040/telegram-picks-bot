"""Volver a elegir modelos antes de cada mes y medir cambios emparejados por fecha."""
from medir_ajuste import *
NAMES={'H':'Híbrido J2','V2':'V2','EU':'UEFA'}
def choose(signals,base,t,ix):
    anchor=score(base,t,ix)
    valid=[]
    for k,p in signals.items():
        for r in [.65,.7,.75,.8,.9,1.]:
            s=score(dict(base,prob=p),t,ix,r)
            if s['log_1x2']>anchor['log_1x2']+.005 or s['signo']<anchor['signo']-int(.003*len(ix)):continue
            valid.append((s['signo']+.25*s['x_aciertos'],-s['log_1x2'],r,k))
    *_,ratio,key=max(valid)
    return key,ratio
def strscore(k):
    return f'{k//24}-{k%24}'
def audit(tag):
    d=load(tag);g=grid(d);phase=d['phase'];t=d['t'];n=len(t)
    y=np.sign(t%24-t//24)+1
    with np.load(OUT/(tag+'_signos.npz'),allow_pickle=False) as f:
        p={k:f[k] for k in f.files}
    calendar=read(OUT/('calendario_uefa.json' if tag=='EU' else 'calendario_ligas.json'))
    stored=read(OUT/(tag+'_eleccion.json'))
    base=g['base']
    # A partir de 350 partidos nacionales o 95 internacionales previos se selecciona entre ajustes.
    policy={}
    for period in sorted(set(phase)):
        cur=phase==period
        cutoff=min(r['cut'] for r,k in zip(calendar,cur) if k)
        tr=np.flatnonzero((phase[:n]<period)&(d['dates'][:n]<cutoff))
        goal,key,ratio='base','base',1.
        if len(tr)>=(95 if tag=='EU' else 350):
            goal=select(g,t,tr)[0]
            key,ratio=choose(p,base,t,tr)
        policy[int(period)]=dict(antes=cutoff,previos=len(tr),config=[goal,key,ratio])
    assert policy[99]['config']==stored['reglas']['Candidato']
    assert policy[max(phase[:n])]['config']==stored['reglas']['Antes del cierre']
    for file in ('_coef_signo.json','_parametros.json'):
        for conf in read(OUT/(tag+file)).values():
            for one in (conf if isinstance(conf,list) else conf['cortes']):
                assert one['ultimo']<one['corte']
    for name,q in g.items():
        assert (q['prob']>0).all() and np.allclose(q['prob'].sum(1),1)
        assert np.all(np.diff(np.sort(q['top'],axis=1),axis=1)>0)
    assert len(set(r['id'] for r in calendar))==len(calendar)
    sets={'Total':np.arange(n),'Cierre':np.where(phase==max(phase[:n]))[0]}
    sets.update({str(v):np.where(phase==v)[0] for v in sorted(set(phase[:n]))})
    sets.update({lg:np.where(d['leagues'][:n]==lg)[0] for lg in sorted(set(d['leagues'][:n]))})
    runs={}; pred={}
    for name in ['Base','Candidato','Progresiva']:
        conf=[policy[int(v)]['config'] if name=='Progresiva' else stored['reglas'][name] for v in phase]
        P=np.stack([p[u][i] for i,(k,u,a) in enumerate(conf)])
        adj=np.array([a for k,u,a in conf])
        pick=decision(P,adj)
        row={f:np.stack([g[k][f][i] for i,(k,u,a) in enumerate(conf[:len(base[f])])]) for f in base}
        row['prob']=P
        metrics={k:score(row,t,ix,adj[ix]) for k,ix in sets.items()}
        for k,ix in sets.items():
            assert metrics[k]['signo']==sum(pick[ix]==y[ix])
            metrics[k]['reemplazos']=int(np.any(np.sort(row['top'][ix],axis=1)!=np.sort(base['top'][ix],axis=1),axis=1).sum())
            metrics[k]['aciertos11']=int(((row['top'][ix,0]==25)&(t[ix]==25)).sum())
        runs[name]=metrics
        pred[name]=dict(prob=P,decision=pick,top=row['top'],ratio=adj)
    # Intervalos sobre cambios de decisión y de clasificación, nunca sobre partidos simulados.
    uncertainty={}
    for name in ['Candidato','Progresiva']:
        def indicators(q):
            return np.column_stack([(t==q['top'][:n,0]),np.any(t[:,None]==q['top'][:n],axis=1),(y==q['decision'][:n])]).astype(float)
        delta=indicators(pred[name])-indicators(pred['Base'])
        days,bins=np.unique(d['dates'][:n],return_inverse=True)
        m=len(days)
        w=np.random.default_rng(240126).multinomial(m,np.full(m,1./m),size=5000)
        sums=np.zeros((m,4))
        np.add.at(sums,bins,np.column_stack([delta,np.ones(len(delta))]))
        bs=w@sums
        intervals=np.quantile(bs[:,:3]/bs[:,[-1]],[.025,.975],axis=0)
        uncertainty[name]=dict(dias=m,intervalos=intervals.T,ganados=(delta>0).sum(0),perdidos=(delta<0).sum(0))
    forecasts=[]
    for i,r in enumerate(calendar):
        row=dict(modelo=NAMES[tag],torneo=r['lg'],fecha=r['d'],jornada=r['wk'],local=r['names'][0],visitante=r['names'][1],
             real='' if i>=n else strscore(t[i]))
        for name,obj in pred.items():
            row.update({name+'_top3':' / '.join(strscore(x) for x in obj['top'][i]),
                name+'_signo':'1X2'[obj['decision'][i]],name+'_p_1':obj['prob'][i,0],
                name+'_p_X':obj['prob'][i,1],name+'_p_2':obj['prob'][i,2],name+'_umbral':obj['ratio'][i]})
        forecasts.append(row)
    export(tag+'_terminados.csv',forecasts[:n])
    export(tag+'_pendientes.csv',forecasts[n:])
    print(tag,policy[99]['config'],[(k,[x['Total'][l] for l in ['primero','top3','signo','uno_uno','x_aciertos','x_elegidas','reemplazos']]) for k,x in runs.items()])
    print('Diferencia Top 3',uncertainty['Candidato']['ganados'][1],uncertainty['Candidato']['perdidos'][1],(100*uncertainty['Candidato']['intervalos'][1]).round(2))
    return dict(perfiles=runs,incertidumbre=uncertainty,politica=policy)
if __name__=='__main__':
    results={tag:audit(tag) for tag in NAMES}
    dump('control.json',results)
    export('comparativa.csv',[dict(modelo=NAMES[tag],perfil=name,corte=k,**v) for tag,r in results.items() for name,b in r['perfiles'].items() for k,v in b.items()])
    assert all(a['Base']['Total']['top3']==n for a,n in zip([x['perfiles'] for x in results.values()],[353,370,66]))
    print('Control de paridad, identificación, tiempo, probabilidades y decisiones correcto.')
