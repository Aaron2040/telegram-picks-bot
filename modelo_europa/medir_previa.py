"""Diagnóstico temporal de componentes sin buscar una semilla que favorezca un resultado."""
import math
import json
from pathlib import Path
import numpy as np
import hibrido as h
from entrenar import PACE, DOM_SD

# Marginalización de la gamma de ritmo e integración de la normal de dominio.
# Da la distribución del mismo generador de goles sin variar por la semilla.
nodes,weights=np.polynomial.hermite.hermgauss(24)
w=weights/np.sqrt(np.pi)
rate=np.exp(nodes[:,None]*np.sqrt(2.)*DOM_SD*np.array([1.,-1.])-DOM_SD**2/2)
home,away=np.indices((30,30))
def gamma(z):return np.vectorize(math.lgamma)(z)
factor=gamma(PACE+home+away)-math.lgamma(PACE)-gamma(home+1)-gamma(away+1)

def matrix(mu):
    intensity=np.asarray(mu)[:,0]*rate
    denominator=np.log(PACE+intensity.sum(axis=1))[:,None,None]
    x,y=np.log(intensity).T
    logp=factor+PACE*math.log(PACE)-(PACE+home+away)*denominator
    logp+=x[:,None,None]*home+y[:,None,None]*away
    return np.einsum('ijk,i->jk',np.exp(logp),w)

def metrics(rows,model):
    hits=np.zeros(3,int)
    loss=0.
    for g,profiles in rows:
        m=matrix(profiles[model])
        i,j=[r[0] for r in g['real']]
        if m.sum()<.999:raise ValueError((m.sum(),np.array(profiles[model])[:,0]))
        p=m[i,j]
        order=np.argsort(-m.ravel(),kind='stable')[:5]
        hits+=[int(i*m.shape[1]+j in order[:k]) for k in [1,3,5]]
        loss-=math.log(p)
    return dict(n=len(rows),top1=int(hits[0]),top3=int(hits[1]),top5=int(hits[2]),perdida=round(loss/len(rows),6))

def compare(data):
    keep={g['key'] for g in data['games'] if g['real']}
    cut=data['revisionHibrido']['corte']
    samples=h.eq.inputs(data)
    effects={g['key']:dict(base=g['hibrido']['estimacion'],ambos=g['hibrido']['ensayo']['estimacion']) for g,x,info in samples}
    for variant in ['once','referencias']:
        rows=[(g,x if variant=='once' else np.zeros_like(x),
               meta if variant=='referencias' else dict(meta,referencia=dict(meta['referencia'],ventaja=0))) for g,x,meta in samples]
        for g,p in h.predictions(rows,cut):effects[g['key']][variant]=p['ensayo']['estimacion']
    out={}
    for section,accept in [
        ('comparacion',lambda g,ref:g['key'] in keep),
        ('directos',lambda g,ref:g['key'] in keep and ref['tipo']=='directo'),
        ('comunes',lambda g,ref:g['key'] in keep and ref['tipo']=='comunes'),
        ('archivo_estilo',lambda g,ref:g['fecha']<cut and g.get('historico') and g['hibrido']['entrenamiento']>=100)]:
        selected=[(g,effects[g['key']]) for g,x,meta in samples if g['real'] and accept(g,meta['referencia'])]
        if selected:out[section]={k:metrics(selected,k) for k in ['base','once','referencias','ambos']}
    return out
if __name__=='__main__':
    import sys
    p=h.a.OUT if '--candidato' not in sys.argv else h.a.OUT.with_name('hibrido_'+h.a.SEASON+'.json')
    report=compare(json.loads(p.read_bytes()))
    h.pf.write(h.FOLDER/'componentes.json',report)
    print(report)
