"""FC.2. Selección cronológica por objetivo. Solo lectura de los modelos fuente."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from datetime import datetime,timezone
import sys,math,json
import numpy as np
HERE=Path(__file__).resolve().parent
PRIV=HERE/'privado'
TRAIN=HERE.parent/'factores_2627'
sys.path.insert(0,str(TRAIN))
from datos_fc import verify,read,save,FACTORS,NAMES
from modelo_fc import numbers,permitted,boot,intervals,stats,apply,scoreline,comp
BASE='V2'
KEYS=['1X2','top1','top3']+NAMES
TOTAL=len(KEYS)
CORE=[0,1,2,3,4,7,8,9,10]
FIXED=['P','V','M','M','C','F','D','T',BASE,BASE,'F','T','V','I',BASE]
TAGS={'P':'Portero y defensa','V':'Visitas UEFA','M':'Diferencias históricas con el mercado',
      'C':'Posiciones en disputa','F':'Carga de minutos','D':'Bloqueos defensivos','T':'Centros y estilo',
      'I':'Cambios de once','O':'Calidad de las ocasiones','V2':'V2 activa'}
def integrity():
    verify()
    for f,digest in read(PRIV/'fuentes.json').items():
        if sha256((TRAIN/f).read_bytes()).hexdigest()!=digest:raise RuntimeError('Entrada alterada '+f)
def baseline(g):
    return {'probabilidad':g['base']['p'],'marcadores':g['base']['top'],'estimacion':g['prior']}
def order(first,other):
    items=list(dict.fromkeys(tuple(t) for t in [first,*other]))
    if len(items)<3:raise ValueError('Faltan marcadores')
    return [list(k) for k in items[:3]]
def merge(base,candidates,selected):
    """Arma todas las salidas sin recibir datos reales del encuentro."""
    if len(selected)!=TOTAL:raise ValueError('Número de objetivos incorrecto')
    effective=[]
    for j,k in enumerate(selected):
        e=candidates.get(k)
        usable=e is not None and j not in (8,9) and e['valid'][j]
        effective.append(k if usable else BASE)
    src=[base if k==BASE else candidates[k] for k in effective]
    p=src[0]['probabilidad']
    if len(p)!=3 or not all(np.isfinite(v) and v>0 for v in p) or abs(sum(p)-1)>1e-10:raise ValueError('1X2')
    top=order(src[1]['marcadores'][0],src[2]['marcadores'])
    estimate=[[r['estimacion'][i][idx] for idx,r in enumerate(src[3:])] for i in range(2)]
    if abs(estimate[0][10]+estimate[1][10]-100)>1e-6:raise ValueError('Posesión')
    return dict(probabilidad=p,marcadores=top,estimacion=estimate,fuentes=effective,
                desplazado=tuple(top[0]) not in [tuple(s) for s in src[2]['marcadores']])
def hits(pred,y):
    h,a=int(y[0,0]),int(y[1,0])
    label=1+(a>h)-(a<h)
    p=pred['probabilidad']
    scores=pred['marcadores']
    vals=np.array(pred['estimacion'],float)
    stats_hits=(np.floor(vals+.5)==np.floor(y+.5)).sum(0)
    return np.array([np.argmax(p)==label,[h,a]==scores[0],[h,a] in scores,*stats_hits],int)
def quality(pred,y):
    h,a=int(y[0,0]),int(y[1,0])
    ll,rps=comp.cuotas.score(pred['probabilidad'],1+(a>h)-(a<h))
    return [*hits(pred,y)[:3],ll,rps]
def select(gains,support,ix):
    """Ganancias por partido frente a V2 en el intervalo permitido."""
    n=support[ix].sum(0)
    s=gains[ix].sum(0)
    answer=[]
    for j in range(TOTAL):
        eligible=[(-s[i,j],-n[i,j],f) for i,f in enumerate(FACTORS) if n[i,j]>=100 and s[i,j]>0]
        answer.append(min(eligible)[2] if eligible else BASE)
    return answer
def load():
    integrity()
    rows=read(TRAIN/'privado/entradas.json')
    params=read(TRAIN/'privado/parametros.json')
    all_candidates=read(TRAIN/'privado/pronosticos.json')
    ix={g['id']:i for i,g in enumerate(rows)}
    assert len(ix)==len(rows)==1320 and len(all_candidates)==6711
    y=np.array([g['actual'] for g in rows],float)
    original=[baseline(g) for g in rows]
    hist=np.stack([hits(o,v) for o,v in zip(original,y)])
    assert list(hist.sum(0)[:3])==[727,125,370]
    gains=np.zeros((len(rows),len(FACTORS),TOTAL),int)
    support=np.zeros_like(gains)
    by_row=[{} for _ in rows]
    for p in all_candidates:
        i=ix[p['id']];k=p['factor'];slot=FACTORS.index(k);g=rows[i]
        par=params[k]['bycut'][p['ajuste']]
        assert k not in by_row[i] and par['last']<par['cut']==g['cut']<=g['day']
        assert par['lg']==g['lg'] and par['w']==g['w']
        est=np.array(p['estimacion'],float)
        valid=(np.array(par['samples'])>=100)&np.isfinite(est).all(0)
        # El selector no conoce si la estadística del partido objetivo se publicará.
        p['valid']=np.array([True,True,True,*valid],bool)
        by_row[i][k]=p
        ok=p['valid'].copy()
        ok[3:]&=np.isfinite(y[i]).all(0)
        support[i,slot]=ok
        gains[i,slot]=(hits(p,y[i])-hist[i])*ok
    return rows,y,original,by_row,gains,support,params

def train(rows,by_row,original,gains,support):
    indices=np.arange(len(rows))
    plans={};output=[];log=[]
    for i,g in enumerate(rows):
        k=g['cut'],g['lg'],g['w']
        if k not in plans:
            ix=permitted(i,rows,indices)
            plans[k]=select(gains,support,ix)
            last=max((rows[j]['day'] for j in ix),default=None)
            if last:assert last<g['cut']
            log.append(dict(corte=g['cut'],liga=g['lg'],jornada=g['w'],ultimo=last,n=len(ix),seleccion=plans[k]))
        output.append(merge(original[i],by_row[i],plans[k]))
    return output,log
def frozen_model(rows,gains,support,params):
    chosen=select(gains,support,np.arange(len(rows)))
    if chosen!=FIXED:raise ValueError('Revisar factores de FC.1')
    return dict(version='FC.2',hasta=max(t['day'] for t in rows),objetivos=KEYS,seleccion=chosen,
        factores={k:params[k]['after_close'] for k in set(chosen) if k!=BASE})
def predict_future(model,day,base,features):
    """Entrada con datos de V2 y características FC.1 previas ya calculadas. Sin escritura."""
    if day<=model['hasta']:raise ValueError('Uso posterior al corte de entrenamiento')
    variants={}
    for k,par in model['factores'].items():
        if k not in features or par is None:continue
        x=np.array(features[k],float)
        if x.shape!=(2,) or not np.isfinite(x).all():continue
        est=apply(x,np.array(base['estimacion'],float),{**par,'weights':np.array(par['weights'])})
        grid,prob=scoreline({'mu':[t[0] for t in base['estimacion']],'p':base['probabilidad']},est[:,0])
        variants[k]=dict(estimacion=est,probabilidad=prob,marcadores=comp.c.leading(grid,3),
                     valid=[True]*3+list((np.array(par['samples'])>=100)&np.isfinite(est).all(0)))
    return numbers(merge(base,variants,model['seleccion']))

def diff(a,b,w):
    d=(b-a).astype(float)
    ci=np.quantile(intervals(w,d),[.025,.975],axis=0)
    out={}
    for j,k in enumerate(['1X2','top1','top3','logloss','rps']):
        out[k]=dict(v2=a[:,j].mean(),fc=b[:,j].mean(),delta=d[:,j].mean(),ic95=ci[:,j])
        if j<3:out[k].update(antes=int(a[:,j].sum()),despues=int(b[:,j].sum()),
                              ganados=int((d[:,j]>0).sum()),perdidos=int((d[:,j]<0).sum()))
    return out

def evaluate(rows,y,before,pred,w):
    a,b=[np.array([quality(o,v) for o,v in zip(items,y)]) for items in (before,pred)]
    assert abs(a[:,3].mean()-.9683610224784338)<1e-10
    results=diff(a,b,w)
    m,n=[np.array([t['estimacion'] for t in items],float) for items in (before,pred)]
    on=np.array([t['fuentes'] for t in pred])!=BASE
    details=stats(m,n,y,on[:,3:],w)
    usable=np.isfinite(m+n+y).all(1)
    h1,h2=[(np.floor(z+.5)==np.floor(y+.5)).sum(1) for z in (m,n)]
    core=np.array(CORE)
    assert usable[:,core].all()
    raw=(h2[:,core]-h1[:,core]).mean(1)/2
    grouped=dict(observaciones=int(len(raw)*2*len(CORE)),v2=int(h1[:,core].sum()),fc=int(h2[:,core].sum()),
                 delta=raw.mean(),ic95=np.quantile(intervals(w,raw),[.025,.975]))
    individual=intervals(w,(h2-h1)/2,usable)
    for j,label in enumerate(NAMES):
        details[label]['ic95_acierto']=np.nanquantile(individual[:,j],[.025,.975])
    leagues={}
    for lg in sorted(set(t['lg'] for t in rows)):
        indices=np.array([i for i,g in enumerate(rows) if g['lg']==lg])
        leagues[lg]=dict(n=len(indices),v2=a[indices,:3].sum(0),fc=b[indices,:3].sum(0),
             logloss=[q[indices,3].mean() for q in (a,b)],estadisticas=[h[indices][:,core].sum() for h in (h1,h2)])
    usage={k:dict(Counter(t['fuentes'][j] for t in pred)) for j,k in enumerate(KEYS)}
    return dict(metricas=results,estadisticas=details,conjunto=grouped,ligas=leagues,uso=usage,
              cambian_1X2=sum(np.argmax(i['probabilidad'])!=np.argmax(j['probabilidad']) for i,j in zip(before,pred)),
              cambia_lista=sum(set(map(tuple,i['marcadores']))!=set(map(tuple,j['marcadores'])) for i,j in zip(before,pred)),
              desplazados=sum(t['desplazado'] for t in pred),alguno=int(on.any(1).sum()),
              decisiones=int(on[:,:3].any(1).sum()),filtro=bool(results['logloss']['delta']<0 and results['top3']['delta']>=0))

def main():
    for name,h in read(PRIV/'cierre.json').items():assert sha256((HERE/name).read_bytes()).hexdigest()==h
    if (HERE/'resultados.json').exists():raise SystemExit('Ensayo cerrado')
    rows,y,before,candidates,gains,support,params=load()
    chronological,trace=train(rows,candidates,before,gains,support)
    trained=frozen_model(rows,gains,support,params)
    reconstruction=[merge(b,c,trained['seleccion']) for b,c in zip(before,candidates)]
    days=[j['day'] for j in rows]
    w=boot(days)
    out=dict(fecha=datetime.now(timezone.utc).isoformat(),n=len(rows),fechas=len(set(days)),cortes=len(trace),
        desde=min(days),hasta=max(days),objetivos=KEYS,nombres=TAGS,fijos=trained['seleccion'],
        cronologico=evaluate(rows,y,before,chronological,w),descriptivo=evaluate(rows,y,before,reconstruction,w))
    integrity()
    save(PRIV/'modelo_fc2.json',numbers(trained))
    save(PRIV/'cortes.json',numbers(trace))
    save(PRIV/'comparacion.json',numbers([dict(id=g['id'],fecha=g['day'],liga=g['lg'],jornada=g['w'],v2=base,
              cronologico=c,descriptivo=f,real=g['actual']) for g,base,c,f in zip(rows,before,chronological,reconstruction)]))
    save(HERE/'resultados.json',numbers(out))
    for k in ('cronologico','descriptivo'):
        e=out[k]
        print(k,e['alguno'],e['decisiones'],e['conjunto']['v2'],e['conjunto']['fc'],e['filtro'])
        for n,s in e['metricas'].items():print(n,s.get('antes'),s.get('despues'),round(s['delta'],6),np.round(s['ic95'],6))
if __name__=='__main__':main()
