"""Prueba de un bloque a la vez. Selección cronológica por log loss de marcador."""
from observaciones import *
import math
from itertools import product
from nucleo import FOLDS, units, fit, predict, nll, output, NAMES

CONFIGS=tuple(product((5,10,20,40),(False,True)))
BASE=(300,15,5)
LABELS={'xg':'V2 + xG','puerta':'V2 + remates a puerta','base':'V2 base'}

def blocks(ms,x,s,signal):
    # Observaciones completas de ambos clubes. El valor histórico se agrega SOLO tras su publicación.
    # Pesos de liga y de equipo usan días UTC. Los priors son comunes al inicio de cada liga.
    league=defaultdict(list)
    team=defaultdict(list)
    day=[date.fromisoformat(m.day).toordinal() for m in ms]
    result={cfg:np.full((len(ms),2,2),np.nan) for cfg in CONFIGS}
    audit=[]
    for i,m in enumerate(ms):
        t=day[i]
        def eligible(j):
            return (0<t-day[j]<=540 and s[j].asof<m.day and
                    (m.season!=ms[j].season or not m.week or ms[j].week<m.week))
        lg=[j for j in league[m.league] if t-day[j]<=365 and eligible(j)]
        prior=1.375 if signal=='xg' else 4.5
        rate=(sum(sum(s[j].values) for j in lg)+40*prior)/(2*len(lg)+40)
        trace=[]
        for side,club in enumerate(m.clubs):
            history=[(j,w) for j,w in team[m.league,club] if eligible(j)][-40:]
            trace.append((len(history),max((s[j].asof for j,w in history),default=None),
                          ms[history[-1][0]].day if history else None))
            if not history: continue
            # La señal ofensiva propia y lo que permite el rival se construyen simétricamente.
            # El ajuste usa la fuerza del oponente que se conocía al iniciar aquel partido.
            obs=[]
            for j,w in reversed(history):
                for_team,against=s[j].values[::1-2*w]
                venue=1.10 if w==0 else .90
                obs.append((2**((day[j]-t)/300),for_team,against,
                            rate*venue*math.exp(.5*x[j,w,2]),
                            rate*(2-venue)*math.exp(.5*x[j,w,1])))
            for count in (5,10,20,40):
                subset=obs[:count]
                weights=[v[0]*2**(-k/(count/2)) for k,v in enumerate(subset)]
                reg=rate*5
                def total(col):
                    return reg+sum(w*r[col] for w,r in zip(weights,subset))
                a,b=total(1),total(2)
                expected=rate*sum(weights)+reg
                for adjusted in (False,True):
                    z=result[count,adjusted]
                    z[i,side,0]=math.log(a/(total(3) if adjusted else expected))
                    z[i,1-side,1]=math.log(b/(total(4) if adjusted else expected))
        audit.append(trace)
        if i in s:
            assert m.score is not None and s[i].asof>=m.day
            league[m.league].append(i)
            for w,c in enumerate(m.clubs):team[m.league,c].append((i,w))
    return result,audit

def fixed_baseline():
    # Las 5 variables y la penalización se eligieron también en todos los cortes históricos del paso 2.
    hist=read(P2/'resultados/seleccion.json')
    assert all(tuple(d['configuracion_previa'])==BASE for d in hist['validacion']
               if d['desde']>='2026-07-01')
    assert tuple(read(P2/'resultados/modelo.json')['config'])==BASE

def train(ms,x,prior,blocks_by_config,signal):
    days,finished,test,y=units(ms)
    group=signal!='base'
    candidates={cfg:np.concatenate([x[:,:,:5],z],axis=2) for cfg,z in blocks_by_config.items()} if group else {None:x[:,:,:5]}
    keys=list(candidates)
    core=(*BASE[:2],7 if group else 5)
    scores=np.zeros(len(keys))
    n=0
    folds=[]
    pred={}
    def save(idx,mu,cut,choice):
        for i,v in zip(np.flatnonzero(idx),mu):
            if test[i]:
                assert i not in pred and cut<=ms[i].day
                pred[i]=(v,cut,choice)
    for cut,end in zip(FOLDS,FOLDS[1:]):
        mask=finished&(days<cut)
        valid=finished&(days>=cut)&(days<end)
        assert end<=FINAL and max(days[mask])<cut
        winner=keys[scores.argmin()] if n else None
        # Seleccionar antes de incorporar la pérdida de este bloque.
        error=[]
        for key,arr in candidates.items():
            model=fit(arr,prior,y,mask,core)
            mu=predict(model,arr,prior,valid)
            if n and key==winner:save(valid,mu,cut,winner)
            error.append(float(nll(mu,y[valid]).sum()))
        folds.append(dict(desde=cut,fin_exclusivo=end,n=int(valid.sum()),elegida_antes=winner,
                          perdida_acumulada_del_bloque=error))
        scores+=error
        n+=int(valid.sum())
    winner=keys[scores.argmin()]
    mask=finished&(days<FINAL)
    arr=candidates[winner]
    model=fit(arr,prior,y,mask,core)
    model.update(variables=NAMES[:5]+([signal+'_favor',signal+'_contra_rival'] if group else []),
                 senal=signal,ventana=winner[0] if group else None,
                 ajuste_rival_localia=winner[1] if group else None,
                 corte_exclusivo=FINAL,ultimo_entrenado=str(max(days[mask])),
                 snapshot=hashlib.sha256(SNAP.read_bytes()).hexdigest(),campos_estimacion=['goles'],
                 validacion=n,log_loss_validacion=float(scores.min()/n))
    idx=test&(days>=FINAL)
    save(idx,predict(model,arr,prior,idx),FINAL,winner)
    assert len(pred)==int(test.sum())
    return model,pred,dict(candidatas=keys,perdidas_medias=(scores/n).tolist(),cortes=folds)

def run():
    protected=integrity()
    fixed_baseline()
    ms=matches()
    series,rejected=collect(ms)
    x,prior=features(ms,BASE[0])
    audit={}
    models={}
    selections={}
    preds={}
    for signal in LABELS:
        if signal!='base':
            block,audit[signal]=blocks(ms,x,series[signal],signal)
        else:block={}
        model,pred,log=train(ms,x,prior,block,signal)
        print(signal,model['entrenados'],model['ventana'],model['ajuste_rival_localia'],model['log_loss_validacion'],flush=True)
        models[signal]=model
        selections[signal]=log
        preds[signal]=pred
    records=[]
    baseline=read(P2/'resultados/pronosticos.json')
    def key(g):return tuple(g[t] for t in ('liga','fecha','local','visita'))
    baseline={key(g):g for g in baseline}
    for i in sorted(preds['base']):
        m=ms[i]
        row=dict(liga=m.league,fecha=m.day,local=m.panel['local'],visita=m.panel['visita'],jornada=m.week)
        for signal in LABELS:
            mu,cut,cfg=preds[signal][i]
            row[signal]=dict(**output(mu),entrenado_antes_de=cut,config_senal=cfg)
            if cfg:
                row[signal]['historial']=[dict(partidos=min(count,cfg[0]),ultima_disponibilidad=stamp,ultimo_partido=last)
                                       for count,stamp,last in audit[signal][i]]
        old=baseline[key(row)]
        assert old['entrenado_antes_de']==row['base']['entrenado_antes_de']
        np.testing.assert_allclose(old['estimacion'],row['base']['estimacion'],atol=1e-11,rtol=0)
        records.append(row)
    assert len(records)==len(baseline)
    write('modelos.json',models)
    write('validacion.json',selections)
    write('pronosticos.json',records)
    write('datos.json',dict(cobertura=coverage(ms,series),descartes=rejected))
    assert integrity()==protected
    write('integridad.json',protected)

if __name__=='__main__':run()
