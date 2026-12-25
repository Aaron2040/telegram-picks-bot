"""Lectura comparativa de las versiones congeladas. No entrena ni registra pronósticos."""
import csv
import json
from pathlib import Path
from collections import Counter
import numpy as np
from modelo_europa.v2.paso15 import capas as c, registro as r
from modelo_europa.v2.paso15.r1 import paralelo
from modelo_europa.v2.paso15.r3.datos import frozen, Fixture

here = Path(r.__file__).resolve().parent
import csv
def folder(i):return here/('r'+str(i))/'resultado'
def rows(i,name='partidos'):
 with (folder(i)/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def key(x):
    return Fixture(*r.ident(dict(x,jornada=int(x['jornada']))))


def compare():
    refs,real=frozen()
    base=sorted(refs, key=lambda g: (g.day,g.league,g.week,str(g)))
    index={g:i for i,g in enumerate(base)}
    n=len(base)
    assert len(real)==n==1320
    ident=['liga','fecha','jornada','local','visita','confianza','real']
    out=[]
    for i in range(1,5):
        data=rows(i)
        assert len(data)==n and set(map(key,data))==set(base)
        with np.load(folder(i)/f'r{i}.npz',allow_pickle=False) as z:
            assert z['orden'].tolist()==[r.gid(dict(x,jornada=int(x['jornada']))) for x in data]
            matrices=z['matriz']
        for j,x in enumerate(data):
            g=key(x)
            assert x['corte_base']==refs[g].through<g.day and g.week>=2
            assert tuple(map(int,x['real'].split('-')))==real[g]
            if i==1:
                original=c.poisson(refs[g].mu)
                near=c.leading(original,5)
                out.append({**{k:x[k] for k in ident},"uefa_px":refs[g].raw[1],"candidatos":['%d-%d'%k for k in near],"distancia":original[near[2]]-original[near[3]],"posicion_real":int(np.flatnonzero(np.argsort(-original.ravel(),kind="stable")==real[g][0]*24+real[g][1])[0]+1)})
        if i==1:
            out.sort(key=lambda x:index[key(x)])
        for j,x in enumerate(data):
            g=key(x)
            obs=out[index[g]]
            assert all(obs[k]==x[k] for k in ident)
            for p,model,mat in [('v_','V2',c.poisson(refs[g].mu)),('r_','R'+str(i),matrices[j])]:
                triple=np.array([float(x[p+k]) for k in ['p1','px','p2']])
                assert min(triple)>0 and abs(sum(triple)-1)<1e-10 and np.min(mat)>=0 and abs(mat.sum()-1)<1e-10
                if p=='v_':
                    assert max(abs(triple-c.calibrated(refs[g].raw)))<1e-10
                top=c.leading(mat,3)
                rank=['%d-%d'%pair for pair in top]
                assert ' / '.join(rank)==x[p+'marcadores']
                h,a=real[g]
                sign=0 if h>a else 1 if h==a else 2
                delta=np.cumsum(triple-np.eye(3)[sign])
                fav='1X2'[np.argmax(triple)]
                v=dict(p1=triple[0],px=triple[1],p2=triple[2],favorito=fav,marcadores=rank,
                       signo=int(fav=='1X2'[sign]),top1=int((h,a)==top[0]),top3=int((h,a) in top),
                       loss1x2=-np.log(triple[sign]),lossMarcador=-np.log(mat[h,a]),rps=np.mean(delta[:2]**2),
                       brierX=(triple[1]-(h==a))**2,masa=sum(mat[k] for k in top),diagonal=np.trace(mat),
                       p00=mat[0,0],p11=mat[1,1],p22=mat[2,2],p3x3=np.trace(mat[3:,3:]),
                       goles_local=float(x[p+'goles_local']),goles_visita=float(x[p+'goles_visita']))
                assert fav==x[p+'favorito'] and all(abs(v[k]-float(x[p+k]))<1e-10 for k in
                    ('signo','top1','top3','loss1x2','lossMarcador','rps'))
                if model=='V2' and i>1:
                    assert all(v[k]==obs[model][k] if isinstance(v[k],(str,list)) else abs(v[k]-obs[model][k])<1e-10 for k in v)
                else:
                    obs[model]=v
        summ=json.loads((folder(i)/'resumen.json').read_bytes())['total']
        for model in ['V2','R'+str(i)]:
            for k in ['signo','top1','top3','loss1x2','lossMarcador','rps']:
                assert abs(np.mean([x[model][k] for x in out])-summ[model][k])<1e-10
    return out


models=['V2','R1','R2','R3','R4']
def draw(x):
    a,b=x['real'].split('-')
    return a==b


def metrics(sample,model):
    rr=[x[model] for x in sample]
    d=[x for x in sample if draw(x)]
    m=dict(n=len(sample),realesX=len(d))
    for k in ['signo','top1','top3','loss1x2','lossMarcador','rps','px','brierX','masa','diagonal','p00','p11','p22','p3x3']:
        s=sum(x[k] for x in rr)
        m[k]=s/len(rr) if k in ['loss1x2','lossMarcador','rps','brierX','masa'] else s
    m.update(favX=sum(v['favorito']=='X' for v in rr),aciertoX=sum(x[model]['favorito']=='X' for x in d),
             top3X=sum(x[model]['top3'] for x in d),top1X=sum(x[model]['top1'] for x in d),
             principal11=sum(v['marcadores'][0]=='1-1' for v in rr),
             aciertos11=sum(x[model]['marcadores'][0]==x['real']=='1-1' for x in sample),
             dentro11=sum('1-1' in v['marcadores'] for v in rr),
             contieneX=sum(any(a==b for a,b in (s.split('-') for s in v['marcadores'])) for v in rr),
             gana=sum(x[model]['top3']>x['V2']['top3'] for x in sample),
             pierde=sum(x[model]['top3']<x['V2']['top3'] for x in sample))
    return m

if __name__=="__main__":
    sample=compare()
    path=Path(__file__).resolve().parent
    snapshot=paralelo.run(False)
    for d in sample:
        assert d["candidatos"][:3]==d["V2"]["marcadores"]
        assert d["candidatos"][:3]==d["R1"]["marcadores"]
        assert (d["posicion_real"]<=3)==bool(d['V2']['top3'])
    with (path/"cruce.json").open("x",encoding="utf8") as f:
        json.dump(dict(estado=snapshot,datos=sample),f,ensure_ascii=False,separators=(",",":"))
    print(len(sample),snapshot)
