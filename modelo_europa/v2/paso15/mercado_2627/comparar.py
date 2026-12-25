"""Comparación retrospectiva A-2627.1. Lectura de una entrega congelada."""
from pathlib import Path
import json, csv, math, re, sys, unicodedata, hashlib
from collections import Counter
from datetime import datetime, timezone
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PRIV=HERE/'privado'
sys.path[:0]=[str(ROOT),str(HERE.parent/'historicos')]
from cobertura import LEAGUES, read_csv
from modelo_europa.v2.paso15 import registro as r, politica, cuotas, capas as c

BOOKS=('B365','BFD','BV','BW','PP','SKB')
WEIGHT=.2
SIGNS='1X2'
SEED=2627
REPS=10000
FIELDS=['acierto','ll','rps','top1','top3','ll_goles']
def check(test,why):
    if not test:raise ValueError(why)

def read(path):
    return json.loads(path.read_bytes())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def normalize(text):
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',text.lower().replace('ı','i')))

def market(row):
    valid={}
    for name in BOOKS:
        try:
            triple=[float(row[name+i]) for i in 'HDA']
        except (KeyError,ValueError,TypeError):
            continue
        if all(1<x<=100000 and math.isfinite(x) for x in triple):
            valid[name]={'cuotas':triple}
    if len(valid)<2:return None,len(valid)
    return np.asarray(politica.market(valid)),len(valid)

def verify_source():
    cut=read(PRIV/'corte.json')
    for name,value in cut['archivos'].items():
        check(digest(ROOT/name)==value,'Ha cambiado un archivo de referencia '+name)
    manifest=[json.loads(line) for line in (PRIV/'origen.jsonl').read_text(encoding='utf8').splitlines()]
    check(len(manifest)==len(LEAGUES) and {m['code'] for m in manifest}==set(LEAGUES),'Descarga incompleta')
    for item in manifest:
        check(item['sha256']==digest(PRIV/(item['code']+'.csv')),'CSV alterado')
    return ROOT/cut['dir']

def source():
    directory=verify_source()
    snapshot=read(directory/'temporada_2627.json')
    games=snapshot['games']+snapshot['historial']
    v=read(directory/'v2.json')
    flags=r.flags()
    check(v['metodo']['version']=='v2_combinada' and snapshot['season']=='2026/27','Versión inesperada')
    check(flags['calibrar'] and flags['simulacion'] and not flags['goles'] and not flags['top3'],'Opciones no corresponden a V2 activa')
    rows={r.ident(row):row for row in v['juegos'].values()}
    check(len(rows)==len(v['juegos']),'Identidad de pronóstico repetida')
    game_map={}
    for g in games:
        if not g.get('real') or g['jornada']<2:continue
        key=r.ident(g)
        check(key in rows and key not in game_map,'Falta la V2 o hay duplicado')
        row=rows[key]
        check(row['hasta']<row['corte']<=g['fecha']<='2026-12-22','Corte de partido')
        game_map[key]=(row,tuple(int(t[0]) for t in g['real']))
    check(len(game_map)==1320,'Cobertura inesperada')
    return game_map,flags

def ext():
    aliases=read(HERE.parent/'historicos/alias.json')
    additions=read(HERE/'clubes.json')
    cross={}
    for code,league in LEAGUES.items():
        dk=code=='DNK'
        for row in read_csv(PRIV/(code+'.csv')):
            check(row.get('Div')==code if not dk else row.get('Season')=='2026/2027','Liga incorrecta')
            date=datetime.strptime(row['Date'],'%d/%m/%Y').date().isoformat()
            check('2026-07-01'<=date<'2027-07-01','Temporada incorrecta')
            def team(k):
                n=row[k].strip()
                return aliases[code].get(n,normalize(additions.get(code,{}).get(n,n)))
            h,a=team('Home' if dk else 'HomeTeam'),team('Away' if dk else 'AwayTeam')
            key=(league,date,h,a)
            check(h and a and h!=a and key not in cross,'Identidad ambigua '+str(key))
            y=tuple(int(row[k]) for k in (('HG','AG') if dk else ('FTHG','FTAG')))
            p,n=market(row)
            cross[key]=(y,p,n)
    return cross

def pairs():
    games,flags=source()
    cross=ext()
    result=[]
    seen=set()
    for (lg,d,w,a,b),(v,real) in sorted(games.items(),key=lambda x:x[0][1:]):
        key=lg,d,normalize(a),normalize(b)
        check(key not in seen,'Duplicado en panel')
        seen.add(key)
        y,q,n=cross.get(key,(None,None,0))
        reason=('Sin cruce exacto' if y is None else 'Marcador en conflicto' if real!=y else
                'Sin consenso previo' if q is None else '')
        result.append(dict(liga=lg,dia=d,jornada=w,local=a,visitante=b,casas=n,motivo=reason,
                           quotes=None if reason else q,row=v,final=real))
    return result,flags

def preview(v,q,flags):
    p=np.asarray(c.signs(v,flags))
    base=c.grid(v,flags,purpose='top3')
    top=[(s['local'],s['visita']) for s in v['marcadores'][:3]]
    check(c.leading(base,3)==top,'La referencia no reproduce el panel')
    check(abs(p.sum()-1)<1e-12 and min(p)>0,'Probabilidades inválidas')
    if q is None:return {'V2':(p,base)}
    check(abs(q.sum()-1)<1e-12 and min(q)>0,'Cuotas inválidas')
    blend=(1-WEIGHT)*p+WEIGHT*q
    control=c.grid(v,flags,purpose='simulacion')
    combined=c.align(base,blend)
    for mat,sign in [(control,p),(combined,blend)]:
        check(np.allclose(np.bincount(c.MASK.ravel(),mat.ravel()),sign,rtol=0,atol=1e-12),'Proyección incoherente')
    return {'V2':(p,base),'Mercado':(q,None),'Mezcla':(blend,combined),'Control':(p,control)}

def evaluate(pred,y):
    p,mat=pred
    ix=0 if y[0]>y[1] else 2 if y[1]>y[0] else 1
    row=[int(np.argmax(p)==ix),*cuotas.score(p,ix)]
    if mat is not None:
        top=c.leading(mat,3)
        row.extend((int(top[0]==y),int(y in top),-math.log(max(mat[y],1e-15))))
    return row

def interval(block,days,reps=REPS):
    dates,ix=np.unique(np.asarray(days),return_inverse=True)
    ix=ix.ravel()
    sums=np.zeros((len(dates),block.shape[1]))
    np.add.at(sums,ix,block)
    n=np.bincount(ix)
    rng=np.random.default_rng(SEED)
    draws=rng.multinomial(len(dates),np.ones(len(dates))/len(dates),size=reps)
    avg=(draws@sums)/(draws@n)[:,None]
    return np.stack((block.mean(0),*np.percentile(avg,[2.5,97.5],axis=0)),axis=1).tolist()

def summarize(group,bootstrap=False):
    size=len(group)
    days=[g['dia'] for g in group]
    blocks={k:np.array([x['metrics'][k] for x in group]) for k in group[0]['metrics']}
    changes={}
    counts={}
    for name,block in blocks.items():
        counts[name]={field:int(block[:,i].sum()) for i,field in enumerate(FIELDS[:block.shape[1]]) if field in ['acierto','top1','top3']}
    for trial,base in [('Mezcla','V2'),('Mercado','V2'),('Mezcla','Mercado'),('Mezcla','Control'),('Control','V2')]:
        if trial not in blocks or base not in blocks:continue
        a,b=blocks[trial],blocks[base]
        cols=min(a.shape[1],b.shape[1])
        delta=a[:,:cols]-b[:,:cols]
        label=trial+'-'+base
        blocks[label]=delta
        changes[label]={k:[int((delta[:,j]>0).sum()),int((delta[:,j]<0).sum())]
                         for j,k in enumerate(FIELDS[:cols]) if k in ['acierto','top1','top3']}
    metrics={}
    block=np.column_stack(list(blocks.values()))
    ci=interval(block,days) if bootstrap else [[x] for x in block.mean(0)]
    offset=0
    for k,v in blocks.items():
        metrics[k]=dict(zip(FIELDS,ci[offset:offset+v.shape[1]]))
        offset+=v.shape[1]
    return dict(n=size,fechas=len(set(days)),desde=min(days),hasta=max(days),aciertos=counts,cambios=changes,metricas=metrics)

def csv_dump(name,rows):
    with (HERE/name).open('x',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader()
        w.writerows(rows)

def run():
    check(not (HERE/'resultado.json').exists(),'Resultado ya registrado')
    rows,options=pairs()
    check(len(rows)==1320,'Muestra inesperada')
    paired=[x for x in rows if not x['motivo']]
    check(len(paired)==1223 and len({x['liga'] for x in paired})==9,'Cobertura cambió')
    original={r.gid(x['row']):preview(x['row'],x['quotes'],options) for x in rows}
    check(len(original)==len(rows),'Identidad repetida')
    detail=[]
    for x in rows:
        preds=original[r.gid(x['row'])]
        x['metrics']={label:evaluate(p,x['final']) for label,p in preds.items()}
        if x['motivo']:continue
        entry={k:x[k] for k in ['liga','jornada','dia','local','visitante','casas']}
        entry['hasta_v2']=x['row']['hasta']
        entry['real']='-'.join(map(str,x['final']))
        for label,(p,mat) in preds.items():
            entry[label+'_signo']=SIGNS[int(np.argmax(p))]
            entry[label+'_ok']=x['metrics'][label][0]
            if mat is not None:
                entry[label+'_top3']=' | '.join(str(i)+'-'+str(j) for i,j in c.leading(mat,3))
                entry[label+'_acierto_top3']=x['metrics'][label][4]
        detail.append(entry)
    reference=summarize([dict(x,metrics={'V2':x['metrics']['V2']}) for x in rows])
    check(reference['aciertos']['V2']=={'acierto':727,'top1':125,'top3':370},'No reproduce control de V2')
    check(abs(reference['metricas']['V2']['ll'][0]-.9683610224784338)<1e-12,'Log loss inicial')
    common=summarize(paired,True)
    by_league={l:summarize([x for x in paired if x['liga']==l]) for l in LEAGUES.values() if any(x['liga']==l for x in paired)}
    recent=summarize([x for x in paired if x['dia']>='2026-11-01'],True)
    counts=Counter(x['motivo'] for x in rows if x['motivo'])
    excluded=[{k:x[k] for k in ('liga','dia','jornada','local','visitante','motivo')} for x in rows if x['motivo']]
    registered=r.wide(r.records())
    n_real=sum(r.gid(x['row']) in registered for x in paired)
    out=dict(utc=datetime.now(timezone.utc).isoformat(),modelo='A-2627.1',nuevos=n_real,
             mercado=WEIGHT,referencia=reference,comunes=common,recientes=recent,ligas=by_league,
             exclusiones=counts,casas=Counter(x['casas'] for x in paired))
    verify_source()
    csv_dump('partidos.csv',detail)
    csv_dump('excluidos.csv',excluded)
    with (HERE/'resultado.json').open('x',encoding='utf8') as f:
        json.dump(out,f,ensure_ascii=False,allow_nan=False,indent=2)
    print('Partidos',common['n'],common['fechas'],dict(counts),n_real)
    print('Aciertos',common['aciertos'])
    print('Cambios',common['cambios']['Mezcla-V2'],common['cambios']['Mezcla-Control'])
    for label in ['V2','Mercado','Mezcla','Mezcla-V2','Mezcla-Control','Mezcla-Mercado']:
        print(label,{k:[round(n,6) for n in v] for k,v in common['metricas'][label].items()})
    print('Noviembre',recent['n'],recent['aciertos'])
if __name__=='__main__':run()
