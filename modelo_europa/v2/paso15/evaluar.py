"""Pruebas predefinidas sobre el mismo corte. Sin búsqueda de parámetros."""
from collections import Counter,defaultdict
import csv,json,math
import numpy as np
from . import registro as r
from . import capas as c
from .cuotas import score

START='2026-11-01'
OUT=r.HERE/'resultados'

def pair():
    games,v=r.source()
    rows=[]
    for g in games:
        if not g.get('real') or g['jornada']<2:continue
        row=v[r.ident(g)]
        assert row['hasta']<row['corte']<=row['fecha']
        rows.append((row,tuple(int(t[0]) for t in g['real'])))
    assert len(rows)==len(set(r.ident(row) for row,_ in rows))
    return sorted(rows,key=lambda xy:r.ident(xy[0]))

def result(y):
    return 0 if y[0]>y[1] else 1 if y[0]==y[1] else 2

def temperature(rows):
    values=[[],[]]
    for row,y in rows:
        p=row['probabilidad'];q=c.calibrated(p)
        assert abs(sum(q)-1)<1e-12 and np.argmax(p)==np.argmax(q)
        if row['fecha']<START:continue
        for bucket,probs in zip(values,(p,q)):
            bucket.append((*score(probs,result(y)),int(np.argmax(probs)==result(y))))
    metrics=[np.mean(m,0) for m in values]
    print('Temperatura',len(values[0]),metrics)
    return metrics

def save(name,rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader();w.writerows(rows)

def deviance(y,mu):
    return sum(2*(exp-obs+(obs*math.log(obs/exp) if obs else 0)) for obs,exp in zip(y,mu))/2

def test_goals(rows):
    factors=c.factors(rows,[r0 for r0,_ in rows])
    groups=defaultdict(list)
    for row,y in rows:
        if row['fecha']<START:continue
        f=factors[r.ident(row)]
        base=c.goal_rates(row,1)
        corrected=c.goal_rates(row,f)
        top=[(p['local'],p['visita']) for p in row['marcadores'][:3]]
        assert c.leading(c.poisson(base),3)==top
        pred=int(np.argmax(c.calibrated(row['probabilidad'])))==result(y)
        vals=[deviance(y,base),deviance(y,corrected),int(y in top),
              int(y in c.leading(c.poisson(corrected),3)),int(pred),int(pred)]
        for lg in ('Total',row['liga']):groups[lg].append(vals)
    table=[]
    for lg,values in sorted(groups.items(),key=lambda x:x[0]=='Total'):
        b=np.array(values);t=b.sum(0).astype(int)
        table.append(dict(liga=lg,n=len(b),dev_base=round(b[:,0].mean(),7),dev_nueva=round(b[:,1].mean(),7),
                  top3_base=t[2],top3_nueva=t[3],signo_base=t[4],signo_nueva=t[5]))
        print(lg,len(b),*b[:,:2].mean(0).round(5),*t[2:])
    save('goles_por_liga.csv',table)
    return b[:,1].mean()<b[:,0].mean() and t[3]>=t[2] and t[5]>=t[4]

def performance(mat,p,y):
    top=c.leading(mat,3)
    return [int(result(y)==np.argmax(p)),int(y==top[0]),int(y in top),*score(p,result(y)),-math.log(max(mat[y],1.e-15))]

def table(rows):
    results=[]
    for row,y in rows:
        if row['fecha']<START:continue
        p=row['probabilidad'];q=c.calibrated(p)
        M=c.poisson(c.goal_rates(row,1))
        A=c.align(M,q)
        assert np.allclose(np.bincount(c.MASK.ravel(),A.ravel()),q,rtol=0,atol=1e-12)
        results.append([performance(M,p,y),performance(A,q,y)])
    a=np.array(results)
    for name,values in zip(('Original','Reescalada'),a.transpose((1,0,2))):
        print(name,len(values),values[:,:3].sum(0).astype(int),values[:,3:].mean(0))
    return bool(np.all(a[:,1,1:3].sum(0)>=a[:,0,1:3].sum(0)) and a[:,1,-1].mean()<=a[:,0,-1].mean())

def final(rows,config):
    fs=c.factors(rows,[g for g,_ in rows]) if config['goles'] else {}
    entries=[]
    for g,y in rows:
        baseline=c.poisson(c.goal_rates(g,1))
        new=c.grid(g,config,fs.get(r.ident(g),1.),'top3')
        p=c.signs(g,config)
        assert np.isclose(new.sum(),1) and np.isclose(sum(p),1)
        assert np.argmax(p)==np.argmax(g['probabilidad'])
        if config['simulacion']:
            sim=c.grid(g,config,fs.get(r.ident(g),1.))
            assert np.allclose(np.bincount(c.MASK.ravel(),sim.ravel()),p,atol=1e-12,rtol=0)
        base_top=[(s['local'],s['visita']) for s in g['marcadores'][:3]]
        assert c.leading(baseline,3)==base_top
        entries.append((g['fecha'],performance(baseline,g['probabilidad'],y),performance(new,p,y)))
    report=[]
    for cutoff in (START,'2026-08-01'):
        for i,name in enumerate(('V2 original','V2 activa'),1):
            vals=np.array([v[i] for v in entries if v[0]>=cutoff])
            line=dict(desde=cutoff,modelo=name,n=len(vals),signo=int(vals[:,0].sum()),top1=int(vals[:,1].sum()),
                      top3=int(vals[:,2].sum()),logloss_1x2=vals[:,3].mean(),rps=vals[:,4].mean(),logloss_marcador=vals[:,5].mean())
            report.append(line)
            print(cutoff,name,len(vals),line['signo'],line['top1'],line['top3'],vals[:,3:].mean(0).round(7))
    save('comparacion.csv',report)
    return report
