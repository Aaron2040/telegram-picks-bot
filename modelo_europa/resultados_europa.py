"""Modelo de marcadores OpenFootball, separado del modelo multivariable."""
from entrenar import read,table,fit,apply,OUT,jsonwrite,result,label
from calendarios import L
import numpy as np
from collections import defaultdict
from itertools import groupby

def data():
    rows=read('calendarios.csv')
    assert len({(r['fecha'],r['liga'],r['local'],r['visita']) for r in rows})==len(rows)
    last={}
    for i,r in enumerate(rows):
        for team in (r['local'],r['visita']): last[r['liga'],team,r['temporada']]=i
    season={k:max(r['temporada'] for r in rows if r['liga']==k) for k in L.values()}
    reserved={v for (league,team,s),v in last.items() if season[league]==s}
    hist=defaultdict(list);x=[];y=[];test=[];cases=[]
    def summary(k):
        h=hist[k]
        def avg(n):
            g=h[-n:];return (np.sum(g,axis=0)+np.array([4.,4.,4.5]))/(3+len(g))
        return np.r_[avg(5),avg(30),min(20,len(h))]
    for _,group in groupby(enumerate(rows),key=lambda v:v[1]['fecha']):
        part=list(group)
        for i,r in part:
            league=r['liga']
            a,b=summary((league,r['local'])),summary((league,r['visita']))
            base=[int(league==l) for l in L.values()]
            if min(a[-1],b[-1])>=3 or i in reserved:
                x.append([np.r_[1,base,a,b],np.r_[0,base,b,a]])
                y.append([[int(r['gL'])],[int(r['gV'])]])
                test.append(i in reserved);cases.append(r)
        for i,r in part:
            if i in reserved:continue
            for name,h,j in (('local','gL','gV'),('visita','gV','gL')):
                gf,ga=int(r[h]),int(r[j])
                hist[r['liga'],r[name]].append([gf,ga,3 if gf>ga else int(gf==ga)])
    return cases,np.array(x),np.array(y),np.array(test)
def evaluate():
    cases,x,y,test=data()
    dates=np.array([r['fecha'] for r in cases])
    forecasts=[]; models={}
    for cut in sorted(set(dates[test])):
        tr=(dates<cut)&~test; ts=(dates==cut)&test
        assert max(dates[tr])<cut
        m=fit(x[tr],y[tr],x.shape[-1],.35)
        models[cut]=dict(n=int(sum(tr)),hasta=str(max(dates[tr])),modelo=m)
        for idx,v in zip(np.where(ts)[0],apply(m,x[ts])[:,:,0]):
            r=cases[idx]
            # Distribución del marcador con Poisson independiente.
            mass=np.ones((2,40))
            for j in range(1,40):mass[:,j]=mass[:,j-1]*v/j
            mass/=mass.sum(1,keepdims=True)
            joint=np.outer(*mass)
            p=np.array([np.tril(joint,-1).sum(),np.trace(joint),np.triu(joint,1).sum()])
            actual=int(result(y[idx,:,0]))
            forecasts.append(dict(**r,pronostico=label(np.argmax(p)),real=label(actual),
                p1=round(p[0],5),pX=round(p[1],5),p2=round(p[2],5),
                goles_local=round(v[0],3),goles_visita=round(v[1],3),
                ajuste_hasta=str(max(dates[tr])),previos_local_hasta_20=int(x[idx,0,-8]),
                previos_visita_hasta_20=int(x[idx,0,-1])))
    assert len(forecasts)==test.sum()
    table('resultados_10_ligas.csv',forecasts)
    jsonwrite(OUT/'modelo_resultados.json',models)
    print(len(read('calendarios.csv')),'partidos de fuente')
    for k in [*L.values(),'Todas']:
        part=[r for r in forecasts if k=='Todas' or r['liga']==k]
        print(k,max(r['fecha'] for r in part),len(part),sum(r['pronostico']==r['real'] for r in part),
              sum(r['real']=='1' for r in part))
if __name__=='__main__':evaluate()
