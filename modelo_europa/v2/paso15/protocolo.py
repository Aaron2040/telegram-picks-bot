"""Registro de candidatos y decisiones sin permisos de despliegue."""
from collections import defaultdict
import json,math
import numpy as np
from . import registro as r, politica as pol, puntuacion as met

DOC=r.HERE/'experimentos.md'
LOG=r.REG.with_name('experimentos.jsonl')
ORDER='ABCDE'
PLACES=['R1.1','M1','X7.3-C1']
def state(events):
    return {x['id']:x['estado'] for x in events if 'estado' in x}

def reserved():
    # La tercera plaza corresponde a C1. X5.1 conserva únicamente el historial.
    return (r.REG.parent/'x73c'/'reserva.json').is_file()

def authorize(name,events,statements=0):
    if reserved():raise ValueError('Tres plazas reservadas para R1.1, M1 y X7.3-C1')
    if name not in list(ORDER):raise ValueError('Hipótesis no registrada')
    history=state(events)
    if name in history:raise ValueError('Experimento ya registrado')
    if name=='E' and statements<300:raise ValueError('Faltan declaraciones')
    if any(k not in history for k in ORDER[:ORDER.index(name)]):raise ValueError('Fuera de orden')
    if list(history.values()).count('retador')>=3:raise ValueError('Máximo tres retadores')

def filter1(rows):
    if not rows:return 'pendiente'
    return 'descartado' if sum(x['dif'] for x in rows)>0 or sum(x['top'] for x in rows)<0 else 'retador'

def verdict(pairs):
    if len({x['id'] for x in pairs})!=len(pairs):raise ValueError('Pares duplicados')
    days=defaultdict(list)
    for x in pairs:
        if not math.isfinite(x['dif']):raise ValueError('Pérdida no válida')
        days[x['fecha']].append(x['dif'])
    n=len(pairs)
    result=dict(n=n,fechas=len(days),estado='pendiente',ic95=None,
        delta_top3=sum(x['top'] for x in pairs),delta_logloss=sum(x['dif'] for x in pairs)/n if n else None)
    if n<300 or len(days)<2:return result
    blocks=np.array([(sum(days[d]),len(days[d])) for d in sorted(days)])
    rng=np.random.default_rng(20261224)
    boot=[]
    for _ in range(100):
        a,b=blocks[rng.integers(len(days),size=(100,len(days)))].sum(axis=1).T
        boot.extend(a/b)
    interval=np.quantile(boot,[.025,.975]).tolist()
    return dict(result,ic95=interval,estado='apto para revisión' if interval[1]<0 and result['delta_top3']>=0 else 'descartado')

def proposal(b,prices,now):
    # Una sola variable. No consulta la última cuota observada DESPUÉS de la emisión.
    if not r.parse(b['V2_cal']['emitido'])<=now<r.parse(b['inicio']):return
    last=pol.last(b,[x for x in prices if r.parse(x['emitido'])<=now])
    if len(last)<2:return
    p=b['V2_cal']['probabilidad'];q=pol.market(last)
    return dict(id='A',partido=b['id'],utc=r.iso(now),modelo='A-80-20-1',
        probabilidad=[.8*a+.2*m for a,m in zip(p,q)],marcadores=b['V2']['marcadores'],
        cuotas={k:c['emitido'] for k,c in last.items()})

def paired(b,trial,actual):
    if r.parse(trial['utc'])>=r.parse(b['inicio']):raise ValueError('Emisión tardía')
    data=[]
    for p,s in [(b['V2_cal']['probabilidad'],b['V2']['marcadores']),(trial['probabilidad'],trial['marcadores'])]:
        data.append(met.stats(b['id'],b['partido'][0],b['inicio'][:10],p,actual,s))
    a,c=data
    return dict(id=b['id'],fecha=b['inicio'][:10],dif=c['logloss']-a['logloss'],top=c['top3']-a['top3'])

def history():
    out=[]
    for p in r.lotes():out+=r.records(p/'retadores.jsonl')
    return out

def process(tmp,rows,final,excluded,report):
    if not DOC.is_file():raise RuntimeError('Falta la inscripción del protocolo')
    events=history()
    status=state(events)
    bases=r.wide(rows);prices=pol.index(rows);new=[]
    now=r.now()
    if reserved():
        report['plazas']=PLACES.copy()
    if 'A' not in status and not reserved():
        eligible=[]
        for k,y in final.items():
            b=bases[k]
            if k in excluded or 'V2_cal' not in b:continue
            # Reproducir la primera ocasión con dos casas publicadas y el modelo emitido.
            arrivals={}
            for item in pol.prices(b,prices[k]):
                arrivals.setdefault(item['casa'].casefold(),r.parse(item['emitido']))
                if len(arrivals)==2:
                    when=max(r.parse(b['V2_cal']['emitido']),*arrivals.values())
                    if when<r.parse(b['inicio']):eligible.append((b,when,y))
                    break
        report['filtroA']=dict(n=len(eligible),minimo=100)
        if len(eligible)>=100:
            authorize('A',events)
            pairs=[paired(b,proposal(b,prices[b['id']],end),y) for b,end,y in eligible]
            new.append(dict(id='A',utc=r.iso(now),estado=filter1(pairs),filtro=1,n=len(pairs),
                delta_logloss=sum(x['dif'] for x in pairs)/len(pairs),delta_top3=sum(x['top'] for x in pairs),
                historial=[x['id'] for x in pairs]))
    if state(events+new).get('A')=='retador':
        original=next(x for x in events+new if x.get('estado')=='retador' and x['id']=='A')
        emitted={x['partido']:x for x in events if x['id']=='A' and 'partido' in x}
        pairs=[paired(bases[k],x,final[k]) for k,x in emitted.items() if k in final and k not in excluded
               and k not in original['historial'] and r.parse(x['utc'])>=r.parse(original['utc'])]
        rep=verdict(pairs);report['retadorA']=rep
        if rep['estado']!='pendiente':
            new.append(dict(rep,id='A',filtro=2,utc=r.iso(now)))
        else:
            for k,b in bases.items():
                if k in emitted or k in excluded or k in final or 'V2_cal' not in b:continue
                x=proposal(b,prices[k],r.now())
                if x:new.append(x)
    r.append(tmp/'retadores.jsonl',new)
    report['protocolo']=state(r.records(LOG)+events+new)
    report['avisos'].append('Retadores activos y resueltos en el protocolo: '+str(report['protocolo'] or 'ninguno')+'.')
    if report.get('filtroA'):report['avisos'].append(f"Filtro de mercado con {report['filtroA']['n']} de 100 resultados requeridos.")
