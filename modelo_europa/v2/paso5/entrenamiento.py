"""Ablación de 3 señales sobre la V2 BT, y regresiones de conteos por equipo."""
from senales import *
from nucleo import top
from datetime import timedelta

def design_for(d,c,code):
    x,prior,versions,extra=d[:4]
    return np.concatenate([x,versions[c],extra[code]],axis=2)

def train_goals(ms,d):
    days,done,target,y=units(ms)
    prior=d[1]
    configs=windows()
    result={k:{} for k in LABELS}
    val=[]
    cumulative={k:0. for k in LABELS}
    hits=Counter()
    n=0
    final_models={}
    for t,cut in enumerate(FOLDS):
        closing=cut==FINAL
        end=None if closing else FOLDS[t+1]
        train=done&(days<cut)
        valid=target&(days>=cut) if closing else done&(days>=cut)&(days<end)
        assert max(days[train])<cut
        c=configs[cut]['puerta']
        fold=dict(desde=cut,hasta_exclusivo=end,n=int(valid.sum()),historial_puerta=c,perdidas={},top3={})
        for code in LABELS:
            z=design_for(d,c,code)
            names=list(NAMES[:5])+['puerta_favor','puerta_permitida_rival']+EXTRA[code]
            assert z.shape[2]==len(names)<25
            model=fit(z,prior,y,train,(*BASE[:2],len(names)))
            model.update(variables=names,corte_exclusivo=cut,ultima_fecha=str(max(days[train])),historial_puerta=c)
            mu=predict(model,z,prior,valid)
            if closing:
                final_models[code]=model
            else:
                loss=float(nll(mu,y[valid]).sum())
                cumulative[code]+=loss
                fold['perdidas'][code]=loss
                hit=sum(tuple(yt) in [(r['local'],r['visita']) for r in top(poisson(mup),3)]
                        for mup,yt in zip(mu,y[valid]))
                hits[code]+=hit
                fold['top3'][code]=hit
            for i,v in zip(np.flatnonzero(valid),mu):
                if target[i]:
                    assert cut<=ms[i].day and i not in result[code]
                    result[code][int(i)]=(cut,v)
        if not closing:
            val.append(fold)
            n+=int(valid.sum())
    assert n==4297 and all(len(p)==1440 for p in result.values())
    assert all(m['entrenados']==10752 for m in final_models.values())
    order=sorted(LABELS,key=cumulative.get)
    ranking=[dict(codigo=k,variante=LABELS[k],n=n,log_loss=cumulative[k]/n,aciertos_top3=hits[k],top3=hits[k]/n) for k in order]
    return result,final_models,dict(cortes=val,orden=ranking,ganador=order[0])

def statistics_history(ms):
    # Diez columnas en el orden del panel. Nueve salidas adicionales a los goles.
    ids=np.array([i for i,m in enumerate(ms) if m.panel])
    ys=np.full((len(ids),2,9),np.nan)
    X=np.full((len(ids),2,9,2),np.nan)
    prior=np.full((len(ids),9),np.nan)
    league=defaultdict(list)
    club=defaultdict(list)
    past=[]
    for k,i in enumerate(ids):
        m=ms[i]
        def legal(j):
            r=ms[ids[j]]
            return r.day<m.day and (r.league!=m.league or r.week<m.week)
        global_hist=[j for j in past if legal(j)]
        lg=[j for j in league[m.league] if legal(j)]
        # Para el arranque de la temporada se contrae hacia la media europea ya observada.
        if global_hist:
            avg=ys[global_hist].mean((0,1))
            prior[k]=(ys[lg].sum((0,1))+40*avg)/(2*len(lg)+40)
        for side,name in enumerate(m.clubs):
            prev=[(j,w) for j,w in club[m.league,name] if legal(j)][-12:]
            if not prev:continue
            weights=2**(-np.arange(len(prev))[::-1]/6)
            for v in (0,1):
                observed=np.array([ys[j,w^v] for j,w in prev])
                X[k,side^v,:,v]=(weights@observed+4*prior[k])/(weights.sum()+4)
        if m.score is not None:
            ys[k]=np.array(m.panel['real'],float)[:,1:]
            assert np.all(ys[k]>=0) and np.isfinite(ys[k]).all()
            past.append(k)
            league[m.league].append(k)
            for w,c in enumerate(m.clubs):club[m.league,c].append((k,w))
    return ids,ys,X,prior

def stat_regression(z,offset,y,mask,idx,names,cut):
    # Arranque con datos de julio. No se estima una regresión con apenas una jornada.
    if mask.sum()<50 or y[mask].sum()==0:
        assert np.isfinite(offset[idx]).all()
        return np.repeat(offset[idx,None],2,axis=1),None
    # Se deja fuera el primer día sin historial para que el offset sea positivo.
    model=fit(z,offset,y,mask,(300,90,z.shape[-1]))
    model.update(variables=names,corte_exclusivo=cut)
    est=predict(model,z,offset,idx)
    assert np.isfinite(est).all()
    return est,model

def train_statistics(ms,d):
    ids,y,stats,prior=statistics_history(ms)
    days=np.array([ms[i].day for i in ids])
    observed=np.isfinite(y[:,0,0])
    to_predict=np.array([ms[i].week>=2 for i in ids])
    forecasts={k:np.full_like(y,np.nan) for k in LABELS}
    final={k:{} for k in LABELS}
    configs=windows()
    cuts=[c for c in FOLDS if '2026-08-01'<=c<=FINAL]
    for j,c in enumerate(cuts):
        before=observed&(days<c)
        idx=to_predict&(days>=c)
        if c!=FINAL:idx&=days<cuts[j+1]
        assert max(days[before])<c
        for code in LABELS:
            common=design_for(d,configs[c]['puerta'],code)[ids]
            for col,name in enumerate(MARKETS[1:]):
                offset=prior[:,col]
                train=before&np.isfinite(offset)&(offset>0)
                matrix=np.concatenate([common,stats[:,:,col,:]],axis=2)
                names=list(NAMES[:5])+['puerta_favor','puerta_permitida_rival']+EXTRA[code]+['a_favor','permitidas_rival']
                mu,model=stat_regression(matrix,offset,y[:,:,col],train,idx,names,c)
                forecasts[code][idx,:,col]=mu
                if c==FINAL:final[code][name]=model
    packed={}
    for code,mu in forecasts.items():
        assert np.isfinite(mu[to_predict]).all() and (mu[to_predict]>=0).all()
        mu[:,:,1]=np.minimum(mu[:,:,1],mu[:,:,0])
        mu[:,:,7]=np.minimum(mu[:,:,7],mu[:,:,0]-mu[:,:,1])
        mu[:,:,8]=np.minimum(mu[:,:,8],mu[:,::-1,1])
        packed[code]={int(i):mu[j] for j,i in enumerate(ids) if to_predict[j]}
    return packed,final

def run():
    before=safeguard()
    ms=matches()
    d=prepare(ms)
    goals,goal_models,val=train_goals(ms,d)
    print('Validación',[(row['variante'],round(row['log_loss'],6),row['aciertos_top3']) for row in val['orden']],flush=True)
    stats,stat_models=train_statistics(ms,d)
    winner=val['ganador']
    write('modelo_v2.json',dict(variante=winner,nombre=LABELS[winner],goles=goal_models[winner],
        estadisticas=stat_models[winner],orden=MARKETS,huella_fuente=hashlib.sha256(SNAP.read_bytes()).hexdigest()))
    write('validacion.json',val)
    write('integridad.json',before)
    table('cobertura.csv',d[-1])
    table('validacion.csv',val['orden'])
    # Caché exacta de pronósticos previos para poder auditar sin repetir el entrenamiento.
    cards=[]
    control=read(P3/'resultados/pronosticos.json')
    for i,r in zip(sorted(goals['BT']),control,strict=True):
        m=ms[i]
        row=dict(fecha=m.day,liga=m.league,jornada=m.week,local=m.panel['local'],visita=m.panel['visita'],
                 corte=goals['BT'][i][0],historial=d[4][i])
        assert all(row[k]==r[k] for k in ('fecha','liga','local','visita'))
        np.testing.assert_allclose(goals['BT'][i][1],np.array(r['puerta']['estimacion'])[:,0],rtol=0,atol=1e-10)
        for code in LABELS:
            v=goals[code][i][1]
            row[code]=dict(estimacion=np.column_stack([v,stats[code][i]]).tolist())
        cards.append(row)
    write('previsiones_auditoria.json',cards)
    assert safeguard()==before
    print('Verificados',len(cards),'pronósticos por variante')
if __name__=='__main__':run()
