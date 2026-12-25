"""Auditar los artefactos cerrados, sin llamar al entrenador ni al registro de emisiones."""
import csv
import json
import numpy as np
from ..r3 import datos as d
from pathlib import Path
from .. import registro as r, capas as c
import hashlib

HOME=Path(__file__).resolve().parent
OUT=HOME/'resultado'

def audit():
    with (OUT/'partidos.csv').open(encoding='utf-8-sig',newline='') as stream:
        rows=list(csv.DictReader(stream))
    rep=json.loads((OUT/'resumen.json').read_text(encoding='utf8'))
    with np.load(OUT/'r1.npz',allow_pickle=False) as saved:
        m,freq,ids=saved['matriz'],saved['frecuencias'],saved['orden']
    p=np.stack([m[:,c.MASK==k].sum(axis=1) for k in range(3)],axis=1)
    n=len(rows)
    d.require(n==rep['total']['n']==len(set(ids))==1320,'Identidad o recuento inválido')
    d.require(m.shape==(n,24,24) and p.shape==(n,3),'Dimensiones')
    d.require(np.min(m)>=0 and np.min(p)>=0,'Probabilidad negativa')
    d.require(max(abs(p.sum(axis=1)-1))<1e-12 and max(abs(m.sum(axis=(1,2))-1))<1e-12,'Masa')
    truth=np.array([list(map(int,x['real'].split('-'))) for x in rows])
    signs=np.where(truth[:,0]>truth[:,1],0,np.where(truth[:,0]<truth[:,1],2,1))
    expected_ids=[r.gid(dict(x,jornada=int(x['jornada']))) for x in rows]
    d.require(expected_ids==ids.tolist(),'Orden de las matrices')
    d.require(all(int(x['jornada'])>=2 and x['corte_base']<x['fecha'] for x in rows),'Cortes')
    idx=np.arange(n)
    flat=m.reshape(n,-1)
    top=np.argsort(-flat,axis=1,kind='stable')[:,:3]
    exact=truth[:,0]*24+truth[:,1]
    hit=top==exact[:,None]
    costs=-np.log(m[idx,truth[:,0],truth[:,1]])
    delta=(p-np.eye(3)[signs]).cumsum(axis=1)
    metrics=dict(top1=hit[:,0],top3=hit.any(axis=1),signo=p.argmax(axis=1)==signs,
                 loss1x2=-np.log(p[idx,signs]),lossMarcador=costs,rps=(delta[:,:2]**2).mean(axis=1))
    for key,values in metrics.items():
        d.require(np.max(abs(values-[float(x['r_'+key]) for x in rows]))<1e-11,key)
        d.require(abs(rep['total']['R1'][key]-values.mean())<1e-11,'Resumen '+key)
    for x,prob,score3 in zip(rows,p,top):
        d.require(np.allclose(prob,[float(x['r_'+k]) for k in ('p1','px','p2')],atol=1e-12,rtol=0),'Terna')
        d.require(' / '.join(f'{i//24}-{i%24}' for i in score3)==x['r_marcadores'],'Top 3')
    code=json.loads((HOME/'version.json').read_text(encoding='utf8'))
    for name,digest in code.items():
        d.require(hashlib.sha256((HOME/name).read_bytes()).hexdigest()==digest,'Versión modificada')
    refs,real=d.frozen()
    views=json.loads((OUT/'previas.json').read_bytes())
    d.require(len(views)==n and np.all(freq.sum(axis=(1,2))==100000) and freq.min()>=0,'Escenas')
    total=np.add.outer(c.AX,c.AX)
    for i,(view,x) in enumerate(zip(views,rows)):
        fixture=d.Fixture(*r.ident(view))
        base=refs[fixture]
        d.require('real' not in view and view['id']==ids[i] and view['hasta']==base.through,'Archivo de previas')
        d.require(real[fixture]==tuple(truth[i]) and tuple(c.leading(m[i],3))==base.top,'Pareja')
        d.require(np.max(abs(p[i]-c.calibrated(base.raw)))<1e-12,'Objetivo 1X2')
        for data,grid in ((view,m[i]),(view['simulacion'],freq[i]/100000)):
            expected=[grid[total>=3].sum(),grid[total<=2].sum(),grid[1:,1:].sum(),
                      grid[:,0].sum()+grid[0,1:].sum()]
            seen=[data[k] for k in ('mas25','menos25','ambos','no_ambos')]
            d.require(max(abs(np.asarray(expected)-seen))<1e-12,'Mercados')
            d.require(max(abs(np.asarray(data['probabilidad'])-
                      [np.tril(grid,-1).sum(),np.trace(grid),np.triu(grid,1).sum()]))<1e-12,'Signos')
        for cell,card in zip(c.leading(m[i],5),view['marcadores'],strict=True):
            d.require(cell==(card['local'],card['visita']) and card['frecuencia']==freq[i][cell]
                      and abs(card['probabilidad']-m[i][cell])<1e-12,'Lista')
        # La probabilidad de las dos primeras opciones puede quedar casi empatada.
        d.require(np.max(abs(grid.sum()-1.))<1e-12 and np.min(m[i])>0,'Soporte')
    return dict(partidos=n,ligas=len({x['liga'] for x in rows}),fechas=len({x['fecha'] for x in rows}),
                exactos=int(hit[:,0].sum()),top3=int(hit.any(axis=1).sum()),signos=int(metrics['signo'].sum()),
                escenarios=int(freq.sum()))

if __name__=='__main__':
    print(audit())
