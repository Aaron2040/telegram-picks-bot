"""Validación de marcadores, signo y calibración sobre el mismo juego de partidos."""
from collections import defaultdict
import csv, hashlib, json, math
from pathlib import Path
import numpy as np
from datos import HERE, ARCH, FINAL, START, SNAP, matches, a
from nucleo import features, HALVES, develop, outcome, poisson, top, output, NAMES

OUT=HERE/'resultados'
MODEL='V2'
HYB='Híbrido J2'
SHORT='Híbrido'
BASE='Frecuencias'
FIELDS=('log_marcador','log_1X2','RPS','top1','top3','signo','Brier_1X2','ECE_1X2')
SEED=20261223
B=10000


def write(file,data):
    (OUT/file).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')


def table(file,rows):
    with (OUT/file).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader()
        w.writerows(rows)


def baseline(ms):
    # Frecuencias empíricas con 40 pseudopartidos. La masa de referencia no depende del resultado.
    fixed=poisson(np.array([1.50,1.20]))*40
    past=defaultdict(list)
    for i,m in enumerate(ms):
        if m.panel and m.score and m.week>=2:
            counts=fixed.copy()
            for other in past[m.league]:
                if other.day<m.day and (other.season<m.season or other.week<m.week):
                    counts[other.score]+=1
            yield i,counts/counts.sum()
        if m.score:past[m.league].append(m)


def hybrid_density(selected):
    # La tabla publicada tiene cinco marcadores. Recobrar la probabilidad de cualquier marcador
    # con la distribución del simulador, incluidas las constantes omitidas para elegir parámetros.
    mu=np.array([np.array(p['estimacion'])[:,0] for p,y in selected])
    y=np.array([y for p,y in selected])
    const=np.array([math.lgamma(a.PACE+h+v)-math.lgamma(a.PACE)
                    -(h+v)*math.log(a.PACE)-math.lgamma(1+h)-math.lgamma(1+v) for h,v in y])
    return np.exp(const-a.score_loss(mu,y))


def grade(g,probs,picks,mass):
    truth=0 if g.score[0]>g.score[1] else 1 if g.score[0]==g.score[1] else 2
    assert abs(sum(probs)-1)<1e-8 and min(probs)>=0 and 0<mass<=1
    pr=np.asarray(probs)
    shown=[(e['local'],e['visita']) for e in picks[:3]]
    assert len(set(shown))==3
    correct=int(np.argmax(pr)==truth)
    return np.array([-np.log(mass),-np.log(max(pr[truth],1e-15)),
           np.mean((np.cumsum(pr)[:2]-(np.arange(2)>=truth))**2),
           int(g.score==shown[0]),int(g.score in shown),correct,
           np.sum((pr-np.eye(3)[truth])**2),max(pr)])


def eval_games(ms,preds):
    rows=[]
    audit=[]
    export=[]
    hybrid={}
    for key in ('movil','hibrido'):
        sel={i:(m.panel[key],m.score) for i,m in enumerate(ms) if m.panel and m.score and
             m.week>=2 and (m.panel.get(key) or {}).get('probabilidad')}
        hybrid[key]=dict(zip(sel,hybrid_density(list(sel.values()))))
    freq=dict(baseline(ms))
    for i,(mu,cut,cfg) in sorted(preds.items()):
        m=ms[i]
        assert cut<=m.day
        card=output(mu)
        meta=dict(liga=m.league,fecha=m.day,jornada=m.week,local=m.panel['local'],visita=m.panel['visita'])
        export.append(dict(**meta,entrenado_antes_de=cut,parametros=cfg,**card))
        if not m.score:continue
        case=dict(**meta,resultado='-'.join(map(str,m.score)),entrenado_antes_de=cut)
        scores={}
        for tag,source in [(MODEL,card),(BASE,None),(HYB,'movil'),(SHORT,'hibrido')]:
            if tag==BASE:
                p=outcome(freq[i]);marks=top(freq[i]);mass=freq[i][m.score]
            elif tag==MODEL:
                p=card['probabilidad'];marks=card['marcadores'];mass=poisson(mu)[m.score]
            else:
                if i not in hybrid[source]:continue
                h=m.panel[source]
                assert h['hasta']<m.day
                p=h['probabilidad'];marks=h['marcadores'];mass=hybrid[source][i]
            values=grade(m,p,marks,mass)
            scores[tag]=values
            audit.append(dict(**case,modelo=tag,prob_local=p[0],prob_empate=p[1],prob_visita=p[2],
                              tres=' / '.join(str(e['local'])+'-'+str(e['visita']) for e in marks[:3]),
                              p_marcador_observado=mass,**dict(zip(FIELDS[:-1],values[:-1]))))
        assert HYB in scores and BASE in scores and MODEL in scores
        rows.append((m,scores))
    write('pronosticos.json',export)
    table('por_partido.csv',audit)
    return rows


def estimates(values,ids,mults):
    # ECE de la clase de máxima probabilidad en 10 intervalos fijos.
    confidence=values[:,-1]
    bins=np.minimum((confidence*10).astype(int),9)
    calibration=[]
    gaps=np.zeros((len(ids),10))
    for b in range(10):
        idx=bins==b
        if idx.any():
            gaps[idx,b]=values[idx,5]-confidence[idx]
            calibration.append(dict(desde=b/10,hasta=(b+1)/10,n=int(idx.sum()),
                    confianza=float(confidence[idx].mean()),observado=float(values[idx,5].mean())))
    groups=np.zeros((mults.shape[1],18))
    np.add.at(groups,ids,np.column_stack([values[:,:7],gaps,np.ones(len(ids))]))
    def stats(means):
        return np.column_stack([means[:,:7],abs(means[:,7:17]).sum(axis=1)])/means[:,17,None]
    return stats(groups.sum(0,keepdims=True))[0],stats(mults@groups),calibration


def compare(subset,labels,rng):
    days,ids=np.unique([m.day for m,_ in subset],return_inverse=True)
    nd=len(days)
    mults=rng.multinomial(nd,np.ones(nd)/nd,size=B)
    aggr={}
    sims={}
    for tag in labels:
        values=np.stack([s[tag] for m,s in subset])
        scores,reps,cal=estimates(values,ids,mults)
        aggr[tag]=dict(metricas=dict(zip(FIELDS,scores.tolist())),
               aciertos=values[:,3:6].sum(0).astype(int).tolist(),
               intervalos=dict(zip(FIELDS,np.quantile(reps,[.025,.975],axis=0).T.tolist())),
               calibracion=cal)
        sims[tag]=reps
    diff={}
    for label in labels[1:]:
        delta=sims[MODEL]-sims[label]
        ci=np.quantile(delta,[.025,.975],axis=0).T
        diff[label]={k:[aggr[MODEL]['metricas'][k]-aggr[label]['metricas'][k],*bounds]
                     for k,bounds in zip(FIELDS,ci.tolist())}
    return dict(n=len(subset),fechas=nd,desde=str(min(days)),hasta=str(max(days)),
                modelos=aggr,diferencias=diff)


def run():
    OUT.mkdir(exist_ok=True)
    ms=matches()
    z={h:features(ms,h) for h in HALVES}
    model,preds,log=develop(ms,z)
    model['snapshot']=hashlib.sha256(SNAP.read_bytes()).hexdigest()
    model['campos_estimacion']=['goles']
    write('modelo.json',model)
    write('seleccion.json',log)
    rows=eval_games(ms,preds)
    assert len(rows)==1320 and len({m.key for m,_ in rows})==len(rows)
    last=[r for r in rows if r[0].day>=FINAL]
    assert len(last)==251 and all(m.day>model['ultimo_entrenado'] for m,_ in last)
    short=[r for r in rows if SHORT in r[1]]
    targets=[('Diciembre',last),('Desde J2',rows),('Híbrido reciente',short)]
    results={}
    rng=np.random.default_rng(SEED)
    for title,sel in targets:
        tags=[MODEL,HYB,BASE] if sel is not short else [MODEL,SHORT,HYB,BASE]
        results[title]=compare(sel,tags,rng)
        for tag,r in results[title]['modelos'].items():
            print(title,len(sel),tag,r['aciertos'],np.round(list(r['metricas'].values()),5),flush=True)
    print('Diferencia diciembre',np.round(list(results['Diciembre']['diferencias'][HYB].values()),5))
    write('evaluacion.json',results)
    byleague=[]
    for window,subset in targets[:2]:
        for league in a.FOLDERS.values():
            group=[r for r in subset if r[0].league==league]
            for tag in (MODEL,HYB,BASE):
                arr=np.stack([s[tag] for m,s in group])
                byleague.append(dict(periodo=window,liga=league,n=len(group),modelo=tag,
                                     **dict(zip(FIELDS[:-1],arr.mean(0)[:-1]))))
    table('por_liga.csv',byleague)
    return results


if __name__=='__main__':
    run()
