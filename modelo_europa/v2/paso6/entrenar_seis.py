"""Prueba cronológica sobre V2 presión, con el once previsto y con el once más partes de bajas."""
from plantilla_previa import *
from nucleo import top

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
    fixed=hashlib.sha256(SNAP.read_bytes()).hexdigest()
    ms=matches()
    d=prepare_six(ms)
    goals,models,val=train_goals(ms,d)
    print('Validación',val['orden'],flush=True)
    stats,aux=train_statistics(ms,d)
    write('validacion.json',val)
    write('modelo_v2.json',dict(variante='V2',goles=models['V2'],estadisticas=aux['V2'],fuente=fixed,orden=MARKETS))
    old=read(P5/'resultados/previsiones_auditoria.json')
    records=[]
    for i,r in zip(sorted(goals['P']),old,strict=True):
        m=ms[i]
        row=dict(fecha=m.day,liga=m.league,jornada=m.week,local=m.panel['local'],visita=m.panel['visita'],
                 corte=goals['V2'][i][0],historial=d[4][i])
        assert all(row[k]==r[k] for k in ('fecha','liga','local','visita'))
        for code in LABELS:
            row[code]=dict(estimacion=np.column_stack([goals[code][i][1],stats[code][i]]).tolist())
        np.testing.assert_allclose(row['P']['estimacion'],r['P']['estimacion'],atol=1e-10,rtol=0)
        records.append(row)
    write('previsiones_auditoria.json',records)
    print('Ancla verificada',len(records),flush=True)
    from medir_seis import evaluate_six
    evaluate_six(ms)

if __name__=='__main__':run()
