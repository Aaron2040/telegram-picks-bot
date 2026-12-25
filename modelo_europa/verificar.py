"""Auditoría de independencia, coherencia y precisión temporal en fechas previas."""
import json,copy
import numpy as np
from entrenar import (OUT,read,table,design,pairrows,last,apply,fit,consistent,simulate,
                      result,PLAYER,MET,CUT,N)
from resultados_europa import data
def audit():
    raw=pairrows(read('equipos.csv'))
    items,x,y,base,dims=design(raw)
    damaged=copy.deepcopy(raw)
    for a,b in damaged:
        if last(a):
            for row in (a,b):
                for k in MET+['pases','centros','tecnico']:row[k]='999'
    other=design(damaged)
    np.testing.assert_array_equal(other[1],x)
    np.testing.assert_array_equal(other[3],base)
    report=json.loads((OUT/'resultados.json').read_text(encoding='utf8'))
    models=json.loads((OUT/'modelos.json').read_text(encoding='utf8'))['cortes']
    arrays=np.load(OUT/'escenarios.npz');sim=arrays['simulaciones']
    assert sim.shape==(49,N,2,7) and sim.min()>=0
    assert np.all(sim[:,:,:,1]>=sim[:,:,:,2]) and np.all(sim[:,:,:,2]>=sim[:,:,:,0])
    expected=np.load(OUT/'entradas_prueba.npz')
    assert np.array_equal(arrays['partidos'],expected['ids'])
    for i,r in enumerate(report['partidos']):
        assert r['id']==arrays['partidos'][i]
        model=models[r['corte']]
        assert model['ultima_fecha']<r['corte']<=r['fecha']
        prediction=np.zeros((2,len(MET)))
        for component in model['componentes']:
            m={k:np.array(v) for k,v in component.items()}
            prediction+=apply(m,expected['x'][i])*m['pesos']
        np.testing.assert_allclose(consistent(prediction),r['estimacion'])
        np.testing.assert_array_equal(simulate(consistent(prediction),int(r['id'])),sim[i])
        assert abs(sum(r['probabilidad'])-1)<1e-8
    cases,_,_,held=data()
    assert len(set(g['liga'] for g,h in zip(cases,held) if h))==10
    assert all(r['ajuste_hasta']<r['fecha'] for r in read('resultados_10_ligas.csv'))
    detail=read('prueba_jugadores.csv')
    rows=[]
    for name in PLAYER:
        truth=np.array([int(r[name+'_real']) for r in detail])
        est=np.array([float(r[name+'_prev']) for r in detail])
        rows.append(dict(metrica=name,n=len(est),mae=round(float(abs(truth-est).mean()),4),
          mae_siempre_cero=round(float(truth.mean()),4),rmse=round(float(np.mean((truth-est)**2)**.5),4),
          rmse_siempre_cero=round(float(np.mean(truth**2)**.5),4)))
    table('metricas_jugador.csv',rows)
    print('Auditoría superada. Alterar las etiquetas finales no cambia las variables. Pesos y simulaciones reproducibles.')
    # Validación anidada con meses anteriores. Nunca usa los pesos elegidos con fechas posteriores.
    dates=np.array([a['fecha'] for a,b in items])
    points=['2017-11-01','2017-12-01','2018-01-01','2018-02-01','2018-03-01','2018-04-01',CUT]
    grid=[(w,r) for w in dims for r in (.05,.3,1.,3.,10.)]
    loss=np.zeros((len(grid),len(MET))); n=0; probs=[]; obs=[]; refs=[];pred=[]
    for i,(start,end) in enumerate(zip(points,points[1:])):
        train=dates<start; test=(dates>=start)&(dates<end)
        p=np.stack([apply(fit(x[train],y[train],w,r),x[test]) for w,r in grid])
        if i>=2:
            rank=np.argsort(loss,axis=0)[:3]
            z=consistent(np.stack([p[rank[:,j],:,:,j].mean(0) for j in range(len(MET))],axis=2))
            for k,mu in zip(np.where(test)[0],z):
                sims=simulate(mu,int(items[k][0]['id']))
                probs.append(np.bincount(result(sims[:,:,0]),minlength=3)/len(sims))
            obs.extend(y[test]);pred.extend(z);refs.extend(base[test]);n+=int(test.sum())
        loss+=np.sum(p-y[test]*np.log(p),axis=(1,2))
    obs=np.array(obs);pred=np.array(pred);refs=np.array(refs)
    actual=result(obs[:,:,0]); guess=np.argmax(probs,axis=1)
    print('Secuencial',n,'1X2',int(sum(actual==guess)),'siempre local',int(sum(actual==0)),
          'empates previstos',int(sum(guess==1)),'reales',int(sum(actual==1)))
    stats=[]
    for j,m in enumerate(MET):
        t=obs[:,:,j].sum(1)
        f=pred[:,:,j].sum(1)
        b=refs[:,:,j].sum(1)
        stats.append(dict(metrica=m,n=n,mae=round(float(np.mean(abs(t-f))),3),
          mae_base=round(float(np.mean(abs(t-b))),3),exactos=int(sum(np.floor(f+.5)==t))))
    table('validacion_secuencial.csv',stats)
    print(stats)
if __name__=='__main__':audit()
