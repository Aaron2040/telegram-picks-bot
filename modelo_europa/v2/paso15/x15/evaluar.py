"""Evaluación por etapas de X15. Solo salidas agregadas en la carpeta pública."""
from .previas import (HERE, CODES, MARKETS, SEASONS, THRESHOLDS, VARIANTS, check, hashed, canonical,
                     index, records, archive, fair, odds, basket, preview, decide)
from .metricas import metrics, calibration, select, passes
from collections import Counter, defaultdict
from fractions import Fraction
from datetime import datetime,timezone
from bisect import bisect_right
import argparse,csv,json,sys
import numpy as np

WORK=HERE/'privado'/'fase2'
OUT=HERE/'fase2'
FIELDS=('regla','mercado','umbral_pct','metodo','universo')
STAGES={'desarrollo':0,'confirmacion':1,'descriptivo':2}
BANDS=('1-1.5','1.5-2','2-3','3-5','5-10','10+')
SIGNS={'1X2':('1','X','2'),'OU25':('mas','menos')}

def utc():return datetime.now(timezone.utc).isoformat()

def stamp(path):
    return hashed(path.read_bytes().replace(b'\r\n',b'\n'))

def versions():
    return {p.name:stamp(p) for p in sorted(HERE.iterdir())
            if p.suffix=='.py' or p.name in ('PROTOCOLO.md','fuentes.csv')}

def reserve(folder,info):
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'inicio.json').open('xb') as f:f.write(canonical(info))

def save(path,items):
    check(len(items)>0,'Tabla vacía')
    with path.open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(items)

def scores(row):
    a,b,r=(row[k] for k in (('HG','AG','Res') if 'HG' in row else ('FTHG','FTAG','FTR')))
    if not a or not b or not r:return None
    x,y=int(a),int(b)
    sign=0 if x>y else 2 if y>x else 1
    check(min(x,y)>=0 and 'HDA'[sign]==r.strip().upper(),'Signo y goles incompatibles')
    return {'1X2':sign,'OU25':int(x+y<3)}

def configs(year,chosen):
    if year==SEASONS[0]:
        for r in ('R1','R2'):
            for m in MARKETS:
                for t in THRESHOLDS:yield (r,m,t,'avg_prop','propio')
    else:
        for r,z in chosen.items():
            if z:yield (r,*z,'avg_prop','propio')
    if year==SEASONS[2]:
        for t in THRESHOLDS:
            for method in VARIANTS[:2]:yield ('R3','1X2',t,method,'propio')

def sensitivities(chosen):
    for r,z in chosen.items():
        if z:
            for method in VARIANTS:
                for pop in ('propio','comun'):
                    if (method,pop)!=('avg_prop','propio'):yield (r,*z,method,pop)

def commit_decisions(folder,configs0,data):
    hashes={}
    for cfg in configs0:
        r,m,t,method,pop=cfg
        check(r in ('R1','R2','R3') and m in MARKETS and (r!='R3' or m=='1X2'),'Configuración')
        decisions=[(k,*decide(p,r,t,method,pop=='comun')) for k,p in data[m].items()]
        raw=canonical(decisions)
        name='_'.join(map(str,cfg))
        with (folder/(name+'.json')).open('xb') as f:f.write(raw)
        hashes[cfg]=hashed(raw)
    return hashes

def liquidate(rows,outcomes,market):
    settled={}
    state={}
    for key,idx,price,reason in rows:
        key=tuple(key)
        if idx is None:state[key]=reason;continue
        y=outcomes[key]
        if y is None:state[key]='pendiente';continue
        state[key]='liquidada'
        settled[key]=(idx,int(idx==y[market]),float(Fraction(price)))
    return settled,state

def summary(cfg,year,lg,days,items,state):
    reasons=Counter(status for k,status in state.items() if lg=='TOTAL' or k[2]==lg)
    sub=[x for x in items if lg=='TOTAL' or x[0][2]==lg]
    q=metrics(days,sub)
    check(q['liquidadas']==reasons['liquidada'],'Pérdida de apuestas')
    return dict(temporada=year,liga=lg,**dict(zip(FIELDS,cfg)),universo_partidos=sum(reasons.values()),
                sin_ambos_consensos=reasons['sin_ambos_consensos'],sin_v2=reasons['sin_V2'],
                sin_consenso_previo=reasons['sin_consenso_previo'],sin_precio_previo=reasons['sin_precio_previo'],
                shin_previo_invalido=reasons['shin_previo_invalido'],bajo_umbral=reasons['umbral'],
                decididas=len(sub)+reasons['pendiente'],pendientes=reasons['pendiente'],anuladas=0,
                sin_hora=sum(k[1]=='99:99' for k,_,_,_ in sub),**q)

def closing_table(closes,year):
    table={}
    for k,row in closes.items():
        for m in MARKETS:
            for name in (VARIANTS if year in SEASONS[:2] else VARIANTS[:2]):
                prices=basket(row,year,m,True)[0] if name.startswith('cesta') else odds(row,'Avg',m,True)
                p=fair(prices,name.endswith('shin'))
                table[k,m,name]=(p,'sin_serie_cierre' if prices is None else 'sin_shin_cierre' if p is None else '')
    return table

def calendar(keys):
    return {lg:sorted({k[0] for k in keys if lg=='TOTAL' or k[2]==lg}) for lg in ['TOTAL',*CODES]}

def add_clv(settled,table,market,variant):
    items=[];fail=Counter()
    for k,(idx,win,o) in settled.items():
        p,reason=table[k,market,variant]
        items.append((k,win,o,o*float(p[idx])-1 if p else None))
        if reason:
            for lg in ('TOTAL',k[2]):fail[lg,reason]+=1
    return items,fail

def measure(year,folder,hashes,truth,table,days):
    results=[]
    for cfg,digest in hashes.items():
        r,m,t,name,pop=cfg
        raw=(folder/('_'.join(map(str,cfg))+'.json')).read_bytes()
        check(hashed(raw)==digest,'Decisiones alteradas')
        settled,status=liquidate(json.loads(raw),truth,m)
        items,fail=add_clv(settled,table,m,name)
        for lg,d in days.items():
            info=summary(cfg,year,lg,d,items,status)
            for k in ('sin_serie_cierre','sin_shin_cierre'):info[k]=fail[lg,k]
            check(info['sin_clv']==info['sin_serie_cierre']+info['sin_shin_cierre'],'CLV')
            results.append(info)
    return results

def diagnostic(year,truth,closes,table,days):
    cells=defaultdict(lambda:defaultdict(list))
    for k,y in truth.items():
        if y is None:continue
        for m in MARKETS:
            o=odds(closes[k],'Avg',m,True)
            if o is None:continue
            for method in VARIANTS[:2]:
                p,_=table[k,m,method]
                if not p:continue
                for i,side in enumerate(SIGNS[m]):
                    band=BANDS[bisect_right([1.5,2,3,5,10],o[i])]
                    for lg in ('TOTAL',k[2]):
                        cells[lg,method][m,side,band].append((k[0],float(p[i]),int(i==y[m])))
    return [dict(temporada=year,liga=lg,metodo=method,**row)
            for (lg,method),c in cells.items() for row in calibration(days[lg],c)]

def composition(year,pre,closes):
    counts=Counter()
    for closing,d in [(False,pre),(True,closes)]:
        for k,v in d.items():
            for m in MARKETS:
                own,names=basket(v,year,m,closing)
                counts[k[2],m,('cierre' if closing else 'previa'),' '.join(names) or 'ninguna',len(names),int(bool(own))]+=1
    return [dict(temporada=year,liga=lg,mercado=m,momento=ts,series=s,n_casas=n,util=u,partidos=c)
        for (lg,m,ts,s,n,u),c in sorted(counts.items())]

def run(stage):
    i=STAGES[stage]
    year=SEASONS[i]
    v=versions()
    check(v['PROTOCOLO.md']=='89e4452e49bbf84f19d604d524d568533e32344790b0f436a558fba6245b4c4b'
          and v['fuentes.csv']=='90567ca91981ca9f82166546dcc3370502d037b58087e0027002ad8fa4dd5b89','Protocolo o ediciones distintos')
    folder=WORK/stage
    out=OUT/stage
    check(not out.exists() and not (folder/'inicio.json').exists(),'Bloque ya iniciado')
    chosen={}
    if i:
        lock=OUT/'desarrollo'/'cierre.json'
        cfg=json.loads(lock.read_bytes())
        check(v==cfg['codigo'] and stamp(lock)==(WORK/'desarrollo'/'huella').read_text(),'Configuración no congelada')
        chosen=cfg['eleccion']
    if i==2:check((OUT/'confirmacion'/'cierre.json').exists(),'Falta la confirmación')
    pre=index(records(year,'pre'))
    v2=archive(pre) if i==2 else {}
    samples={m:{k:preview(row,year,m,v2.get(k) if m=='1X2' else None) for k,row in pre.items()} for m in MARKETS}
    days=calendar(pre)
    reserve(folder,dict(utc=utc(),codigo=v,eleccion=chosen))
    hashes=commit_decisions(folder,list(configs(year,chosen)),samples)
    if i==1:hashes.update(commit_decisions(folder,list(sensitivities(chosen)),samples))
    if i==0:
        # Sellar también los escenarios de sensibilidad antes de unir los finales.
        # Solo se abrirán las decisiones del candidato que resulte elegido.
        extra={}
        for m in MARKETS:
            for t in THRESHOLDS:
                extra.update(commit_decisions(folder,list(sensitivities({r:(m,t) for r in ('R1','R2')})),samples))
    sealed_at=utc()
    # Una vez escritas las decisiones, se abre la vista de liquidación y luego la de cierre.
    truth={k:scores(row) for k,row in index(records(year,'real')).items()}
    closes=index(records(year,'cierre'))
    check(pre.keys()==truth.keys()==closes.keys(),'Identidades')
    table=closing_table(closes,year)
    results=measure(year,folder,hashes,truth,table,days)
    if i==0:
        chosen=select(results)
        hashes.update(extra)
        chosen_extra={cfg:extra[cfg] for cfg in sensitivities(chosen)}
        results.extend(measure(year,folder,chosen_extra,truth,table,days))
    verdict={}
    if i==1:
        for rule,z in chosen.items():
            matches=[a for a in results if a['liga']=='TOTAL' and a['regla']==rule and a['metodo']=='avg_prop' and a['universo']=='propio']
            check(len(matches)==int(z is not None),'Candidato de confirmación incorrecto')
            verdict[rule]=('inevaluable' if not z else 'pasa' if passes(matches[0]) else 'no pasa')
    tmp=folder/'tablas'
    tmp.mkdir()
    if results:
        save(tmp/'medidas.csv',results)
        save(tmp/'global.csv',[r for r in results if r['liga']=='TOTAL'])
    save(tmp/'calibracion.csv',diagnostic(year,truth,closes,table,days))
    if i<2:save(tmp/'cestas.csv',composition(year,pre,closes))
    if i==0:
        grid=[dict(**r,elegible=int(r['liquidadas']>=300),elegida=int(chosen[r['regla']]==[r['mercado'],r['umbral_pct']]))
              for r in results if r['liga']=='TOTAL' and r['metodo']=='avg_prop' and r['universo']=='propio']
        check(len(grid)==12,'Rejilla incompleta')
        save(tmp/'rejilla.csv',grid)
    log=dict(temporada=year,inicio=json.loads((folder/'inicio.json').read_bytes())['utc'],
             cierre_decisiones_principales=sealed_at,fin=utc(),codigo=v,python=sys.version.split()[0],
             numpy=np.__version__,eleccion=chosen,confirmacion=verdict,partidos=len(pre),
             finales=sum(z is not None for z in truth.values()),
             decisiones={'_'.join(map(str,k)):h for k,h in hashes.items()},
             tablas={p.name:stamp(p) for p in tmp.glob('*.csv')})
    if i==2:log['r3']=dict(archivados=1320,vinculados=len(v2),sin_previa=96,fecha_discrepante=1,posteriores_con_cuotas=0)
    lock=tmp/'cierre.json'
    lock.write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    (folder/'huella').write_text(stamp(lock),encoding='ascii')
    OUT.mkdir(exist_ok=True)
    tmp.rename(out)
    print(stage,year,len(pre),chosen,verdict,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('stage',choices=STAGES)
    run(ap.parse_args().stage)
