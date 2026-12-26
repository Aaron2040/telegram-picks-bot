"""Resultados X1c.1. Agregados y pronósticos derivados, nunca observaciones originales."""
from .rodante import ROOT, CACHE, NAMES, GRID, TARGETS, prepare, frozen, replay, inputs, glm
from collections import defaultdict
import numpy as np
import csv, json, hashlib

def metrics(k,y,p):
    result=glm.measure(k,p,y)
    m=result[k]
    row=dict(n=len(p),mae=m['mae'],exactos=m['aciertos'])
    if k=='goles':
        row.update(signo=result['signo']['aciertos'],logloss=result['signo']['logloss'],
                   rps=result['signo']['rps'],principal=result['marcador']['top1'],
                   top3=result['marcador']['top3'],loss_marcador=result['marcador']['logloss'])
    return row

def rank(row):
    return (round(row.get('logloss',row['mae']),12),-row['l2'],row['vida'])

def distribution(x):
    import math
    z=np.arange(50)
    pm=np.exp(np.log(x[:,None])*z-x[:,None]-np.array([math.lgamma(j+1) for j in z]))
    mat=np.outer(*pm)
    prob=[np.tril(mat,-1).sum(),np.trace(mat),np.triu(mat,1).sum()]
    assert abs(sum(prob)-1)<1e-10
    top=[f'{k//50}-{k%50}' for k in np.argsort(-mat.ravel(),kind='stable')[:3]]
    return prob+top

def match(g):
    return hashlib.sha256(json.dumps([g['lg'],str(g['day']),g['teams']]).encode()).hexdigest()[:20]

def interval(test,k,a,b,y,name):
    # Comparación pareada por fecha, condicional a la configuración elegida.
    dates,idx=np.unique([g['day'].toordinal() for g in test],return_inverse=True)
    n=len(dates)
    boot=np.random.default_rng(2612).multinomial(n,np.ones(n)/n,size=2000)
    size=boot@np.bincount(idx)
    def measures(pred):
        outcome={'MAE_'+k:np.abs(pred-y).mean(1)}
        if k=='goles':
            scenarios=[distribution(x) for x in pred]
            p=np.array([s[:3] for s in scenarios])
            real=(1-np.sign(y[:,0]-y[:,1])).astype(int)
            actual=[f'{int(h)}-{int(v)}' for h,v in y]
            outcome.update(logloss=-np.log(p[np.arange(len(y)),real]),
                RPS=np.square(np.cumsum(p-np.eye(3)[real],1)[:,:2]).mean(1),
                signo=(p.argmax(1)==real).astype(float),
                principal=np.array([s[3]==t for s,t in zip(scenarios,actual)],float),
                top3=np.array([t in s[3:] for s,t in zip(scenarios,actual)],float))
        return outcome
    old,new=measures(a),measures(b)
    for metric,prev in old.items():
        diff=new[metric]-prev
        lo,hi=np.quantile((boot@np.bincount(idx,weights=diff))/size,[.025,.975])
        yield [name,metric,len(test),n,prev.mean(),new[metric].mean(),diff.mean(),lo,hi]

def export():
    rows=prepare()
    summary=[]
    intervals=[]
    best=[]
    bygame=defaultdict(dict)
    index={}
    for k in TARGETS:
        arrays={half:np.load(CACHE/f'{k}-{half}.npz',allow_pickle=False)
                for half in (180,365,730)}
        for name in NAMES:
            pool,test,mask,spec=inputs(rows,k,name)
            observed=np.array([g['actual'][k] for g in test],float)
            ref,support=replay(frozen(name),k,test)
            assert np.array_equal(support,mask)
            common=dict(nombre=name,objetivo=k,soporte=int(mask.sum()),fechas=len({g['day'] for g in test}))
            cold=dict(**common,modo='fijo',vida='',l2=spec['lambda_l2'],**metrics(k,observed,ref))
            summary.append(cold)
            options=[]
            for half,reg in GRID:
                p=arrays[half][name+str(reg)]
                option=dict(**common,modo='rodante',vida=half,l2=reg,**metrics(k,observed,p))
                summary.append(option)
                options.append(option)
            win=min(options,key=rank)
            best.extend([cold,win])
            hot=arrays[win['vida']][name+str(win['l2'])]
            intervals.extend(interval(test,k,ref,hot,observed,name))
            for g,ok,a,b in zip(test,mask,ref,hot,strict=True):
                key=match(g)
                index[key]=g
                for mode,values in [('fijo',a),('rodante',b)]:
                    row=bygame[key,name,mode]
                    row[k]=values
                    if k=='goles':row['respaldo']=int(not ok)
        for f in arrays.values():f.close()
    with (ROOT/'intervalos.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['modelo','metrica','n','fechas','fijo','rodante','delta','ic025','ic975'])
        w.writerows(intervals)
    assert len(bygame)==4*3208
    for out,arr in [('rejilla.csv',summary),('seleccion.csv',best)]:
        with (ROOT/out).open('w',encoding='utf8',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(arr[0]),lineterminator='\n')
            writer.writeheader();writer.writerows(arr)
    with (ROOT/'predicciones.csv').open('w',encoding='utf8',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['partido','fecha','liga','modelo','modo','respaldo_goles','p1','px','p2',
                    'principal','segundo','tercero']+[k+'_'+side for k in TARGETS for side in ['local','visita']])
        for (key,name,mode),row in bygame.items():
            g=index[key]
            w.writerow([key,g['day'],g['lg'],name,mode,row['respaldo'],*distribution(row['goles']),
                        *[v for k in TARGETS for v in row.get(k,['',''])]])
    with (CACHE/'claves.csv').open('w',encoding='utf8',newline='') as out:
        w=csv.writer(out)
        w.writerow(['id','liga','fecha','local','visita'])
        for key,g in index.items():w.writerow([key,g['lg'],g['day'],*g['teams']])
    report=['# X1c.1 | Evaluación de desarrollo 2024/25','',
        'Se partió de 3.249 partidos de liga en 2023/24. Se ajustó antes de cada fecha manteniendo fijas las escalas iniciales. No se usó carga europea. En las filas de X1a sin factores se recurre al núcleo de la misma configuración. Las versiones fijas provienen del archivo X1. No hay selección ni evaluación en la temporada reservada.','',
        'Los parámetros rodantes se eligieron en este mismo periodo. Las predicciones de cada configuración son anteriores al resultado, pero la elección retrospectiva de la mejor usa toda la muestra. Es una comparación exploratoria.','',
        '| Modelo | Modo | Vida | L2 | 1X2 | Principal | Top 3 | Log loss 1X2 | RPS | Log loss marcador |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for v in best[:4]:
        report.append('| {nombre} | {modo} | {vida} | {l2} | {signo} | {principal} | {top3} | {logloss:.5f} | {rps:.5f} | {loss_marcador:.5f} |'.format(**v))
        print(report[-1])
    report+=['','MAE por equipo. La posesión se mide en puntos porcentuales.','',
        '| Variable | Partidos | Núcleo fijo | Núcleo rodante | X1a fijo | X1a rodante |',
        '|---|---:|---:|---:|---:|---:|']
    for k in TARGETS:
        block=[r for r in best if r['objetivo']==k]
        report.append(f"| {k} | {block[0]['n']} | "+' | '.join(f"{r['mae']:.4f}" for r in block)+' |')
    report+=['','Los [intervalos descriptivos](intervalos.csv) usan 2.000 remuestreos pareados por fecha, condicionados a los parámetros elegidos, sin corregir el sesgo de selección. Cada resultado tiene el detalle en [selección](seleccion.csv) y [rejilla](rejilla.csv). Las [predicciones por partido](predicciones.csv) usan un ID derivado, con diccionario de clubes local. Los campos vacíos carecen de cobertura comparable. Football-Data por autorización declarada. Posesión derivada de [XG Mind de ddzyx](https://github.com/ddzyx/xgmind-football-xg-dataset), CC BY 4.0.']
    (ROOT/'INFORME.md').write_text('\n'.join(report)+'\n',encoding='utf8')

if __name__=='__main__':export()
