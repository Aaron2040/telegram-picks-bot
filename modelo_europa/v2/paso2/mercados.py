"""Unir solo mercados publicados para la misma competición, fecha y pareja local/visita."""
import json
import math
from collections import Counter
from urllib.parse import urlsplit
import numpy as np
from evaluar import HERE, OUT, write, table
from datos import SNAP, FREEZE
from nucleo import poisson, outcome

LIMIT=.70
FIELDS=('liga','fecha','local','visita')


def key(g):
    return tuple(g[k] for k in FIELDS)


def line(data):
    if not data:return None
    v=data['linea']
    if v not in data['vista'] or not math.isfinite(v) or v<0 or v%1!=.5:
        raise ValueError('Se necesita una línea publicada de medio punto')
    return v


def offers(pred,g,market,observed):
    if not market or not key(g)==key(pred)==key(market) or g['real'] is not None or g['fecha']<=observed:
        return []
    uri=urlsplit(market['url'])
    if uri.scheme!='https' or uri.hostname!='www.betfair.es' or not uri.path.startswith('/apuestas/'):
        raise ValueError('Referencia incorrecta')
    joint=poisson(np.array(pred['estimacion'])[:,0])
    h,d,a=outcome(joint)
    assert np.allclose([h,d,a],pred['probabilidad'],atol=1e-10)
    rows=[]
    def add(name,options,source='V2',threshold=None):
        call,prob=max(options,key=lambda t:t[1])
        assert 0<=prob<=1
        rows.append(dict(mercado=name,seleccion=call,linea=threshold,
                         probabilidad=float(prob),modelo=source))
    if market['signo']:
        add('1X2',[(g['local']+' gana',h),('Empate',d),(g['visita']+' gana',a)])
    if market['doble']:
        add('Doble oportunidad',[('1X — '+g['local']+' o empate',h+d),('2X — '+g['visita']+' o empate',a+d)])
    if market['ambos']:
        yes=joint[1:,1:].sum()
        add('Ambos marcan',[('Ambos marcan',yes),('No marcan ambos',1-yes)])
    def overunder(label,threshold,over,source):
        amount=str(threshold).replace('.',',')+' '+label
        add(label.capitalize(),[('+'+amount,over),('−'+amount,1-over)],source,threshold)
    goals=line(market.get('goles'))
    if goals is not None:
        total=np.add.outer(np.arange(len(joint)),np.arange(len(joint)))
        overunder('goles',goals,joint[total>goals].sum(),'V2')
    corners=line(market.get('corners'))
    if corners is not None:
        # Esta variable permanece separada de los goles de V2. Nunca aproximar con la línea más cercana.
        matching=[e for e in g.get('movil',{}).get('desglose',[])
                  if e['stat']==3 and e['side']==2 and e['line']==corners and e.get('n',0)>0]
        if len(matching)==1:
            e=matching[0]
            p=e['lineHits']/e['n']
            overunder('córners',corners,p if e['over'] else 1-p,'Híbrido J2')
    rows.sort(key=lambda x:-x['probabilidad'])
    for row in rows:
        row['destacada']=row['probabilidad']>=LIMIT
    return rows


def run():
    snap=json.loads(SNAP.read_bytes())
    ref=json.loads((HERE/'referencia_betfair.json').read_bytes())
    events={key(e):e for e in ref['eventos']}
    assert len(events)==len(ref['eventos'])
    future={key(g):g for g in snap['games'] if g['real'] is None}
    assert set(events)<=set(future)
    output=[]
    detail=[]
    for pred in json.loads((OUT/'pronosticos.json').read_bytes()):
        if key(pred) not in future:continue
        g=future[key(pred)]
        event=events.get(key(pred))
        rows=offers(pred,g,event,ref['fecha_consulta'])
        entry={k:g[k] for k in FIELDS}
        entry.update(casa=ref['casa'],fecha_consulta=ref['fecha_consulta'],
                     enlace=event['url'] if rows else None,
                     estado='Referencia publicada' if rows else 'Sin línea verificada')
        detail.extend(dict(**entry,**row) for row in rows)
        output.append(dict(**entry,mercados=rows))
    assert len(output)==len(future)
    write('lineas.json',output)
    table('lineas.csv',detail)
    print('Con líneas',sum(bool(e['mercados']) for e in output),'de',len(output),
          'partidos con destacadas',sum(any(r['destacada'] for r in e['mercados']) for e in output))
    print(Counter(r['mercado'] for r in detail),sum(r['destacada'] for r in detail))


if __name__=='__main__':
    run()
