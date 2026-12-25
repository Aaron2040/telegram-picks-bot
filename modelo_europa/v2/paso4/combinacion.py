"""Combinar sin cambiar la V2 anterior. Una finalista por validación temporal."""
from perfiles import (np, read, frozen, matches, fixed_baseline, prepare, save, table, SNAP,
                      P3, BASE, FINAL, OUT, FREEZE, hashlib)
from nucleo import FOLDS, fit, units, predict, nll, output, NAMES, poisson
import evaluar as ev

NAMES4={'B':list(NAMES[:5]),'X':['xg_favor','xg_contra_rival'],
        'T':['remates_puerta_favor','remates_puerta_contra_rival'],
        'F':['definicion_xg','conversion_puerta'],'K':['paradas_portero_probable_rival'],
        'P':['posesion','posesion_rival']}
CANDIDATES=('B','BX','BT','BXT','BXTF','BXTK','BXTP','BXTFK','BXTFP','BXTKP','BXTFKP')
ALL='BXTFKP'
TITLES={'B':'V2 base','X':'xG','T':'remates a puerta','F':'definición','K':'portero','P':'posesión'}

def title(key):
    return ' + '.join(TITLES[ch] for ch in key)

def choose(stats):
    return min(stats,key=lambda code:(stats[code],len(code),code))

def windows():
    # El paso 3 eligió cada ventana en cortes anteriores. Se conserva esa decisión antes de cada bloque.
    log=read(P3/'resultados/validacion.json')
    result={}
    for k in ('xg','puerta'):
        hist=log[k]
        total=np.zeros(len(hist['candidatas']))
        for i,c in enumerate(hist['cortes']):
            assert c['desde']==FOLDS[i] and c['fin_exclusivo']==FOLDS[i+1]<=FINAL
            earlier=tuple(hist['candidatas'][int(total.argmin())]) if i else (20,True)
            if i:assert earlier==tuple(c['elegida_antes'])
            result.setdefault(c['desde'],{})[k]=earlier
            total+=c['perdida_acumulada_del_bloque']
        result.setdefault(FINAL,{})[k]=tuple(hist['candidatas'][int(total.argmin())])
    return result

def design_for(code,inputs,win):
    x,prior,stats,extra=inputs[:4]
    parts={'B':x,'X':stats['xg'][win['xg']],'T':stats['puerta'][win['puerta']],**extra}
    return np.concatenate([parts[k] for k in code],axis=2)

def validate(ms,inputs):
    days,done,test,y=units(ms)
    prior=inputs[1]
    win=windows()
    accum={k:0. for k in CANDIDATES}
    hits={k:0 for k in CANDIDATES}
    n=0
    folds=[]
    predictions={}
    final_model=None
    for idx,cut in enumerate(FOLDS):
        closing=cut==FINAL
        end=None if closing else FOLDS[idx+1]
        train=done&(days<cut)
        valid=test&(days>=cut) if closing else done&(days>=cut)&(days<end)
        assert max(days[train])<cut
        winner=choose(accum) if n else None
        if closing:
            assert n==4297 and int(train.sum())==10752
        fold=dict(desde=cut,hasta_exclusivo=end,n=int(valid.sum()),ventanas=win[cut],
                  validaciones_previas=n,ganador_previo=winner,perdida={},top3={})
        for code in CANDIDATES:
            arr=design_for(code,inputs,win[cut])
            variables=[s for k in code for s in NAMES4[k]]
            assert len(variables)==arr.shape[2]<25
            model=fit(arr,prior,y,train,(*BASE[:2],len(variables)))
            model['variables']=variables
            mu=predict(model,arr,prior,valid)
            if not closing:
                loss=float(nll(mu,y[valid]).sum())
                fold['perdida'][code]=loss
                accum[code]+=loss
                # Solo para auditar la selección. Los aciertos no se suman al objetivo.
                count=0
                for v,g in zip(mu,y[valid].astype(int)):
                    grid=poisson(v)
                    best=np.argsort(-grid.ravel(),kind='stable')[:3]
                    count+=int(g[0]*grid.shape[1]+g[1] in best)
                fold['top3'][code]=count
                hits[code]+=count
            elif code==winner:
                final_model=dict(**model,codigo=code,descripcion=title(code),ventanas=win[cut],
                    entrenado_hasta=str(max(days[train])),validacion=n,log_loss_validacion=accum[code]/n,
                    objetivo='log_loss_marcador',fuente=hashlib.sha256(SNAP.read_bytes()).hexdigest(),
                    corte_exclusivo=FINAL,campos_estimacion=['goles'])
            if code in (winner,ALL,'BXT','B','BX','BT'):
                for i,v in zip(np.flatnonzero(valid),mu):
                    if not test[i]:continue
                    assert winner and cut<=ms[i].day
                    r=predictions.setdefault(int(i),dict(corte=cut,codigo=winner))
                    if code==winner:r['seleccionada']=v
                    if code==ALL:r['completa']=v
                    if code in ('BXT','B','BX','BT'):r[code]=v
        folds.append(fold)
        if not closing:n+=int(valid.sum())
    assert len(predictions)==int(test.sum())==1440
    ranking=[dict(codigo=k,nombre=title(k),log_loss=accum[k]/n,n=n,aciertos=hits[k],
                  top3=hits[k]/n,elegida=k==final_model['codigo'])
             for k in sorted(accum,key=lambda k:accum[k])]
    assert ranking[0]['elegida']
    return final_model,predictions,folds,ranking

def format_records(ms,predictions,trace):
    old=read(P3/'resultados/pronosticos.json')
    def key(g):return tuple(g[t] for t in ('liga','fecha','local','visita'))
    control={key(g):g for g in old}
    records=[]
    for i,p in sorted(predictions.items()):
        m=ms[i]
        g=dict(liga=m.league,fecha=m.day,jornada=m.week,local=m.panel['local'],visita=m.panel['visita'])
        previous=control[key(g)]
        for code,s in [('B','base'),('BX','xg'),('BT','puerta')]:
            np.testing.assert_allclose(p[code],np.array(previous[s]['estimacion'])[:,0],rtol=0,atol=1e-10)
        records.append(dict(**g,**output(p['seleccionada']),codigo=p['codigo'],corte_exclusivo=p['corte'],
                            historial=trace[i]))
    return records

def run():
    protect=frozen()
    fixed_baseline()
    ms=matches()
    inputs=prepare(ms)
    model,preds,folds,ranking=validate(ms,inputs)
    records=format_records(ms,preds,inputs[4])
    print('Selección',model['codigo'],model['variables'],model['observaciones'],flush=True)
    print('Validación',[(r['codigo'],round(r['log_loss'],6),r['aciertos']) for r in ranking],flush=True)
    print('Cortes',[(f['desde'],f['ganador_previo']) for f in folds],flush=True)
    save('seleccion.json',dict(candidatos=ranking,cortes=folds))
    save('modelo_v2.json',model)
    save('pronosticos.json',records)
    table('validacion.csv',ranking)
    table('datos.csv',inputs[-1])
    save('integridad.json',protect)
    from medicion import report
    report(ms,preds,records,model)
    assert frozen()==protect

if __name__=='__main__':run()
