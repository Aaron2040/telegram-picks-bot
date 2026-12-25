"""Auditar los artefactos cerrados, sin llamar al entrenador ni al registro de emisiones."""
import csv
import json
import numpy as np
from . import datos as d
from .. import registro as r

OUT=d.HERE/'resultado'

def audit():
    with (OUT/'partidos.csv').open(encoding='utf-8-sig',newline='') as stream:
        rows=list(csv.DictReader(stream))
    rep=json.loads((OUT/'resumen.json').read_text(encoding='utf8'))
    with np.load(OUT/'r2.npz',allow_pickle=False) as saved:
        m,p,ids=saved['matriz'],saved['probs'],saved['orden']
    n=len(rows)
    d.require(n==rep['total']['n']==len(set(ids))==1320,'Identidad o recuento inválido')
    d.require(m.shape==(n,24,24) and p.shape==(n,3),'Dimensiones')
    d.require(np.min(m)>=0 and np.min(p)>=0,'Probabilidad negativa')
    d.require(max(abs(p.sum(axis=1)-1))<1e-12 and max(abs(m.sum(axis=(1,2))-1))<1e-12,'Masa')
    truth=np.array([list(map(int,x['real'].split('-'))) for x in rows])
    signs=np.where(truth[:,0]>truth[:,1],0,np.where(truth[:,0]<truth[:,1],2,1))
    expected_ids=[r.gid(dict(x,jornada=int(x['jornada']))) for x in rows]
    d.require(expected_ids==ids.tolist(),'Orden de las matrices')
    d.require(all(int(x['jornada'])>=2 and x['corte_base']<x['fecha'] and x['ultimo_entrenamiento']<x['fecha'] for x in rows),'Cortes')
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
        d.require(abs(rep['total']['R2'][key]-values.mean())<1e-11,'Resumen '+key)
    for x,prob,score3 in zip(rows,p,top):
        d.require(np.allclose(prob,[float(x['r_'+k]) for k in ('p1','px','p2')],atol=1e-12,rtol=0),'Terna')
        d.require(' / '.join(f'{i//24}-{i%24}' for i in score3)==x['r_marcadores'],'Top 3')
    d.require(sum(int(x['modificado']) for x in rows)==rep['cambian']['n'],'Cambios')
    with (OUT/'coeficientes.csv').open(encoding='utf-8-sig',newline='') as stream:
        d.require(all(min(int(x['inicios']),int(x['otros']))>=5 for x in csv.DictReader(stream)),'Umbral individual')
    return dict(partidos=n,ligas=len({x['liga'] for x in rows}),fechas=len({x['fecha'] for x in rows}),
                exactos=int(hit[:,0].sum()),top3=int(hit.any(axis=1).sum()),signos=int(metrics['signo'].sum()))

if __name__=='__main__':
    print(audit())
