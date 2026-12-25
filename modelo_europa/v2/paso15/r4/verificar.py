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
    with np.load(OUT/'r4.npz',allow_pickle=False) as saved:
        m,u,ids=saved['matriz'],saved['uefa'],saved['orden']
        freq,time=saved['frecuencias'],saved['minutos']
    p=np.stack([np.tril(u,-1).sum(axis=(1,2)),np.trace(u,axis1=1,axis2=2),np.triu(u,1).sum(axis=(1,2))],axis=1)**1.25
    p/=p.sum(axis=1,keepdims=True)
    n=len(rows)
    d.require(n==rep['total']['n']==len(set(ids))==1320,'Identidad o recuento inválido')
    d.require(m.shape==(n,24,24) and p.shape==(n,3),'Dimensiones')
    d.require(np.min(m)>=0 and np.min(p)>=0,'Probabilidad negativa')
    d.require(max(abs(p.sum(axis=1)-1))<1e-12 and max(abs(m.sum(axis=(1,2))-1))<1e-12,'Masa')
    truth=np.array([list(map(int,x['real'].split('-'))) for x in rows])
    signs=np.where(truth[:,0]>truth[:,1],0,np.where(truth[:,0]<truth[:,1],2,1))
    expected_ids=[r.gid(dict(x,jornada=int(x['jornada']))) for x in rows]
    d.require(expected_ids==ids.tolist(),'Orden de las matrices')
    d.require(all(int(x['jornada'])>=2 and x['corte_base']<x['fecha'] and x['hasta']<x['fecha'] for x in rows),'Cortes')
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
        d.require(abs(rep['total']['R4'][key]-values.mean())<1e-11,'Resumen '+key)
    for x,prob,score3 in zip(rows,p,top):
        d.require(np.allclose(prob,[float(x['r_'+k]) for k in ('p1','px','p2')],atol=1e-12,rtol=0),'Terna')
        d.require(' / '.join(f'{i//24}-{i%24}' for i in score3)==x['r_marcadores'],'Top 3')
    d.require(np.all(freq.sum(axis=(1,2))==100000) and np.all(time>=0),'Control de simulaciones')
    d.require(np.max(abs(u.sum(axis=(1,2))-1))<1e-12 and u.min()>=0,'Matriz UEFA')
    sides=np.stack([(freq.sum(axis=k)@np.arange(24)) for k in (2,1)],axis=1)
    d.require(np.array_equal(time[:,:2].sum(axis=2),sides),'Minutos y resultados muestreados')
    archive=r.REG.parent/'r4_1/actas'/'cronologia.json'
    code=json.loads((HOME/'version.json').read_bytes())
    for name,digest in code.items():
        file=archive if name=='cronologia.json' else HOME/name
        d.require(hashlib.sha256(file.read_bytes()).hexdigest()==digest,'Versión modificada')
    refs,real=d.frozen()
    history=json.loads(archive.read_bytes())
    with (OUT/'cortes.csv').open(encoding='utf-8-sig',newline='') as f:cuts=list(csv.DictReader(f))
    days=np.array([x['fecha'] for x in rows])
    leagues=np.array([x['liga'] for x in rows])
    weeks=np.array([int(x['jornada']) for x in rows])
    cards=np.array([sum(t[3] for t in history[k]) for k in ids])
    for batch in cuts:
        lg=batch['liga'];wk=int(batch['jornada'])
        prior=(days<batch['fecha']) & ((leagues!=lg)|(weeks<wk))
        d.require(prior.sum()==int(batch['anteriores']) and max(days[prior],default='')==batch['hasta'],'Fuga temporal')
        d.require(int(batch['goles'])==truth[prior].sum() and cards[prior].sum()==int(batch['rojas_campo']),'Datos de ajuste')
    examples=json.loads((OUT/'escenas.json').read_bytes())
    for i,(x,view) in enumerate(zip(rows,examples,strict=True)):
        key=d.Fixture(*r.ident(dict(x,jornada=int(x['jornada']))))
        cut=cuts[int(x['corte'])]
        d.require((cut['fecha'],cut['jornada'],cut['liga'])==(x['fecha'],x['jornada'],x['liga']),'Corte cruzado')
        d.require(real[key]==tuple(truth[i]) and refs[key].through==x['corte_base'],'Pareja')
        d.require(view['id']==ids[i] and 'real' not in view and len(view['escenas'])==5,'Escenas')
        for scene in view['escenas']:
            current=[0,0,0,0]
            last=0
            for minute,k,*expected in scene:
                tick=float(minute.rstrip('+'))+.5*minute.endswith('+')
                current[k]+=1
                d.require(tick>=last and expected==current,'Orden de acciones')
                last=tick
            d.require(freq[i,current[0],current[1]]>=1,'Resultado de la escena')
    return dict(partidos=n,ligas=len(set(leagues)),fechas=len(set(days)),cortes=len(cuts),
                goles=int(truth.sum()),rojas=int(cards.sum()),simulados=int(freq.sum()),
                trayectorias=n*5,exactos=int(hit[:,0].sum()),top3=int(hit.any(axis=1).sum()),signos=int(metrics['signo'].sum()))

if __name__=='__main__':
    print(audit())
