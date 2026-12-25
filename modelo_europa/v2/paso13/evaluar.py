"""Puntuación posterior al entrenamiento. Remuestreo apareado de fechas y resultados por partido."""
import json,csv
import numpy as np
from pathlib import Path
OUT=Path(__file__).resolve().parent/'resultados'
META=[('H','Híbrido','_mc'),('V2','V2',''),('H','Híbrido integrado','')]
VARS={'sin':'Sin UEFA','panel':'Publicado','uefa':'Con UEFA directa'}
def table(file,rows):
    with (OUT/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader();w.writerows(rows)
def load():
    p={}
    for nm in ['modelos','simulacion']:
        with np.load(OUT/(nm+'.npz'),allow_pickle=False) as data:p.update({k:data[k] for k in data})
    return p
def grade(data,tag,suffix,v):
    y=data['real']
    known=y[:,0]*24+y[:,1]
    sign=np.sign(y[:,1]-y[:,0])+1
    key=tag+'_'+v+suffix
    prob=data[key+'_prob'];top=data[key+'_top']
    assert np.isfinite(prob).all() and np.all(prob>0) and np.allclose(prob.sum(1),1)
    assert top.shape==(len(y),3) and all(len(set(row))==3 for row in top)
    pick=prob.argmax(1)
    count=(top==known[:,None])
    ll=-np.log(prob[np.arange(len(y)),sign])
    return np.column_stack((count[:,0],count.any(1),pick==sign,ll)),top,pick,prob
def paired(delta,dates):
    u,j=np.unique(dates,return_inverse=True)
    sum_=np.zeros((len(u),delta.shape[1]))
    np.add.at(sum_,j,delta)
    rng=np.random.default_rng(241226)
    samples=rng.multinomial(len(u),np.full(len(u),1/len(u)),size=10000)
    limits=np.quantile(samples@sum_/(samples@np.bincount(j))[:,None],[.025,.975],axis=0)
    return [dict(metrica=k,diferencia=float(c.mean()),ic95=ci.tolist(),ganados=int((c>0).sum()),
            perdidos=int((c<0).sum())) for k,c,ci in zip(['top1','top3','1X2'],delta.T,limits.T)]
def main():
    data=load()
    days=data['fecha'];y=data['real']
    cohort=[('Desde J2',np.ones(len(y),bool)),('Diciembre',days>='2026-12-01')]
    cohort.extend((lg,data['liga']==lg) for lg in sorted(set(data['liga'])))
    info={};summary=[]
    details=[dict(fecha=d,liga=lg,jornada=j,local=teams[0],visita=teams[1],real=f'{a}-{b}') for d,lg,j,teams,(a,b)
             in zip(days,data['liga'],data['jornada'],data['equipos'],y)]
    for tag,label,suff in META:
        result={};audit={}
        for v,name in VARS.items():
            r,t,p,q=grade(data,tag,suff,v)
            result[v]=r
            for scope,mask in cohort:
                k=r[mask];n=len(k)
                row=dict(modelo=label,entrenamiento=name,muestra=scope,n=n,top1=int(k[:,0].sum()),top3=int(k[:,1].sum()),
                   signo=int(k[:,2].sum()),pct_top3=round(k[:,1].mean()*100,3),pct_1x2=round(k[:,2].mean()*100,3),
                   logloss_1x2=round(float(k[:,3].mean()),6))
                summary.append(row)
                if scope=='Desde J2':audit[v]=row
            for i,line in enumerate(details):
                prefix=label+' '+name
                line[prefix+' top3']=' / '.join(str(code//24)+'-'+str(code%24) for code in t[i])
                line[prefix+' 1X2']='1X2'[int(p[i])]
                for k,c in enumerate('1X2'):line[prefix+' prob '+c]=round(float(q[i,k]),6)
                line[prefix+' acierto top3']=int(r[i,1])
                line[prefix+' acierto 1X2']=int(r[i,2])
        for comp in ('panel','sin'):
            change=result['uefa'][:,:3]-result[comp][:,:3]
            audit['contra_'+comp]=paired(change,days)
        info[label]=audit
        print(label,[(v,audit[v]['top3'],audit[v]['signo']) for v in VARS],
              [np.round(np.array(z['ic95'])*100,2).tolist() for z in audit['contra_panel'][1:]])
    table('partidos.csv',details)
    table('comparacion.csv',summary)
    (OUT/'metricas.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':main()
