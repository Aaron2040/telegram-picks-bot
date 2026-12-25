"""Comparar en los mismos partidos una corrección por frecuencias observadas de marcadores y otra para pocos goles."""
from novedades import *
from itertools import product
import csv
def test():
    obs={ (r['fecha'],r['liga'],r['local'],r['visita']):tuple(map(int,r['final'].split('-'))) for r in csv.DictReader((OUT/'partidos.csv').open(encoding='utf-8-sig'),delimiter=';')}
    data=[(x, obs[k]) for x in read(OUT/'pronosticos.json') if (k:=(x['fecha'],x['liga'],x['local'],x['visita'])) in obs]
    assert len(data)==1320
    extent=16
    days=np.array([r['fecha'] for r,y in data])
    y=np.array([a*extent+b for r,(a,b) in data])
    assert all(max(pair)<extent for r,pair in data)
    mu=np.array([[v[0] for v in r['estimacion']] for r,t in data])
    q=np.arange(extent)
    pm=np.exp(-mu[:,:,None]+np.log(mu)[:,:,None]*q-np.array([math.lgamma(k+1) for k in q]))
    joint=(pm[:,0,:,None]*pm[:,1,None,:]).reshape(len(y),-1)
    configs=list(product([0,.05,-.05,.10,-.10],[None,30,100,300,1000],['general','favorito','ritmo','liga']))
    bucket={'general':np.zeros(len(y)),'liga':np.array([r['liga'] for r,t in data]),'favorito':np.digitize(mu[:,0]-mu[:,1],[-.5,.5]),'ritmo':np.digitize(mu.sum(1),[2.4,3.0])}
    cumulative=np.zeros(len(configs));hits=np.zeros(len(configs));report=[]
    for start,end in zip(['2026-08','2026-09','2026-10','2026-11','2026-12'],['2026-09','2026-10','2026-11','2026-12','2027-01']):
        train=days<start
        valid=(days>=start)&(days<end)
        best=int(cumulative.argmin())
        for t,(rho,smoothing,seg) in enumerate(configs):
            if start=='2026-12' and t!=best:continue
            p=joint[valid].copy()
            a,b=mu[valid].T
            p[:,0]*=1-rho*a*b
            p[:,1]*=1+rho*a
            p[:,extent]*=1+rho*b
            p[:,extent+1]*=1-rho
            if smoothing:
                for group in set(bucket[seg][valid]):
                    j=train&(bucket[seg]==group)
                    if not j.any():continue
                    prior=joint[j].mean(0)
                    obs_freq=np.bincount(y[j],minlength=extent**2)
                    factor=(obs_freq+prior*smoothing+1)/(prior*(j.sum()+smoothing)+1)
                    p[bucket[seg][valid]==group]*=factor
            p=p.clip(1e-16)
            p/=p.sum(1,keepdims=True)
            loss=-np.log(p[np.arange(len(p)),y[valid]]).sum()
            ids=np.argsort(-p,axis=1)[:,:3]
            count=int(np.any(ids==y[valid,None],axis=1).sum())
            if start!='2026-12':
                cumulative[t]+=loss
                hits[t]+=count
            if t==best:
                report.append(dict(mes=start,n=int(valid.sum()),configuracion=configs[t],log_loss=loss/len(p),aciertos=count,
                          masa_media=float(np.take_along_axis(p,ids,axis=1).sum(1).mean())))
    out=dict(variantes=85,cortes=report,top3=sum(k['aciertos'] for k in report),n=len(y),
             top3_esperado=float(np.sort(joint,axis=1)[:,-3:].sum(1).mean()),
             supera_mitad=int((np.sort(joint,axis=1)[:,-3:].sum(1)>.5).sum()))
    write('prueba_frecuencias.json',out)
    print(out['top3'],out['n'],out['top3_esperado'],out['supera_mitad'],report[-1])
if __name__=='__main__':test()
