"""X15, fase 0. Inventario de precios publicados, sin leer resultados ni calcular retornos."""
import csv
import io
import json
import os
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from math import isfinite
from collections import Counter
from .instantanea import HERE, DEST, CODES

NAMES=dict(zip(CODES,('Inglaterra','España','Italia','Alemania','Francia','Países Bajos',
                      'Portugal','Bélgica','Turquía','Dinamarca')))
BOOKS={'B365':'bet365','BFE':'Betfair Exchange','BF':'Betfair','BW':'Bwin',
       'PS':'Pinnacle','WH':'William Hill','1XB':'1xBet','BV':'BetVictor',
       'BFD':'Betfred','BMGM':'BetMGM','CL':'Coral','LB':'Ladbrokes',
       'PP':'Paddy Power','SKB':'SKB (nombre por confirmar)','Avg':'Promedio','Max':'Máxima'}
MARKETS={'1X2':('H','D','A'),'OU25':('>2.5','<2.5'),'AH':('AHH','AHA')}
SEASONS={'2425':'2024/25','2526':'2025/26','2627':'2026/27'}

def columns(book,market,closing):
    prefix=('P' if book=='PS' and market!='1X2' else book)+('C' if closing else '')
    return tuple(prefix+t for t in MARKETS[market])

def decimal(x):
    try:d=float(x)
    except (ValueError,TypeError):return None
    return d if isfinite(d) else None

def line(row,closing):
    n=decimal(row.get('AHCh' if closing else 'AHh'))
    return n if n is not None and (4*n).is_integer() else None

def complete(row,book,market,closing):
    if market=='AH' and line(row,closing) is None:return False
    return all((decimal(row.get(k)) or 0)>1 for k in columns(book,market,closing))

def available(fields,market):
    return [b for b in BOOKS if any(set(columns(b,market,t))<=fields for t in (False,True))]

def eligibility(row,market,book):
    # Solo cuenta disponibilidad. Se exige consenso previo y al cierre en la misma línea.
    return (complete(row,'Avg',market,False) and complete(row,'Avg',market,True)
            and complete(row,book,market,False)
            and (market!='AH' or line(row,False)==line(row,True)))

def count(rows,market,books):
    result=Counter()
    for row in rows:
        pre,end=({b for b in books if complete(row,b,market,c)} for c in (False,True))
        fixed=market!='AH' or line(row,False)==line(row,True)
        result['previa']+=bool(pre)
        result['cierre']+=bool(end)
        result['ambas']+=bool(pre & end)
        result['misma_linea']+=bool(pre & end) and fixed
        result['cambio_linea']+=bool(pre & end) and not fixed
        result['con_consenso']+=bool(pre) and fixed and complete(row,'Avg',market,False) and complete(row,'Avg',market,True)
    return dict(result)

def read_season(root,season,lg):
    dir0=DEST if season=='2627' else root
    name=(lg+'.csv' if lg=='DNK' or season=='2627' else season+'/'+lg+'.csv')
    rec=[q for q in map(json.loads,(dir0/'origen.jsonl').read_text(encoding='utf8').splitlines())
         if (q.get('code')==lg if season=='2627' else q['archivo']==name)]
    data=(dir0/name).read_bytes()
    meta=next(q for q in rec if q['sha256']==sha256(data).hexdigest())
    feed=csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
    fields=set(feed.fieldnames)
    keys={tag for b in BOOKS for market in MARKETS for c in (False,True) for tag in columns(b,market,c)}
    unexpected={k for k in fields if k.endswith(('>2.5','<2.5','AHH','AHA')) or
                (k.endswith('H') and k[:-1]+'D' in fields and k[:-1]+'A' in fields)}-keys
    if unexpected:raise ValueError((lg,season,unexpected))
    keep=keys|{'AHh','AHCh'}
    days=[]
    seen=set()
    rows=[]
    for raw in feed:
        if lg=='DNK':
            if raw['Season']!=SEASONS[season][:5]+'20'+season[2:]:continue
            teams=raw['Home'],raw['Away']
        else:
            if raw['Div']!=lg:raise ValueError('División distinta')
            teams=raw['HomeTeam'],raw['AwayTeam']
        day=datetime.strptime(raw['Date'],'%d/%m/%Y').date()
        if not (day.year==2000+int(season[:2])+(day.month<7) and all(teams) and teams[0]!=teams[1]):
            raise ValueError('Comprobar identidad o temporada')
        key=(day,*teams)
        if key in seen:raise ValueError('Fecha y equipos duplicados')
        seen.add(key)
        days.append(day)
        rows.append({k:raw[k] for k in keep & fields})
    return rows,fields,dict(primera=min(days),ultima=max(days),url=meta['url'],descarga_utc=meta.get('utc',meta.get('descarga')),sha256=meta['sha256'])

def write(name,rows):
    with (HERE/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def main():
    root=Path(os.environ['FD_ROOT'])/'modelo_europa/datos/footballdata'
    inventory,details,inputs=[],[],[]
    for season,year in SEASONS.items():
        for lg in CODES:
            rows,fields,info=read_season(root,season,lg)
            head=dict(temporada=year,liga=NAMES[lg],codigo=lg,partidos=len(rows))
            inputs.append(dict(**head,**info))
            for market in MARKETS:
                ids=available(fields,market)
                base=dict(**head,mercado=market)
                by={}
                for b in ids:
                    z=count(rows,market,[b])
                    assert z['con_consenso']==sum(eligibility(row,market,b) for row in rows)
                    details.append(dict(**base,casa=BOOKS[b],prefijo=b,**z))
                    by[b]=z
                def lookup(b,k):return by.get(b,{}).get(k,0)
                z=count(rows,market,ids)
                picks=[b for b in ids if b not in ('Avg','Max')]
                labels=lambda which: ' '.join(b for b in picks if lookup(b,which))
                inventory.append(dict(**base,**z,avg_pre=lookup('Avg','previa'),avg_c=lookup('Avg','cierre'),
                    avg_par=lookup('Avg','misma_linea'),max_pre=lookup('Max','previa'),max_c=lookup('Max','cierre'),
                    max_par=lookup('Max','misma_linea'),casas_pre=labels('previa'),casas_c=labels('cierre'),
                    r1_disponible=lookup('Max','con_consenso'),bet365_disponible=lookup('B365','con_consenso'),
                    bet365_par=lookup('B365','misma_linea')))
    write('fuentes.csv',inputs)
    write('inventario.csv',inventory)
    write('casas.csv',details)
    for season in SEASONS.values():
        for m in MARKETS:
            items=[i for i in inventory if i['temporada']==season and i['mercado']==m]
            print(season,m,*(sum(i[k] for i in items) for k in
                ('partidos','previa','cierre','ambas','misma_linea','cambio_linea','avg_par','max_par','r1_disponible','bet365_disponible','bet365_par')))
    # Selección por cobertura sobre 2024/25 exclusivamente. BFE es un intercambio.
    candidates=Counter()
    for row in details:
        if row['temporada']=='2024/25' and row['prefijo'] not in ('BFE','Max','Avg'):
            candidates[row['prefijo']]+=row['con_consenso']
    print('Casas 24/25',candidates.most_common())

if __name__=='__main__':main()
