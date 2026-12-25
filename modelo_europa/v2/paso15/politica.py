"""Reglas prospectivas. Los precios tienen hora de observación y de recepción."""
from collections import defaultdict
from statistics import median
import math, csv, os, tempfile
from . import registro as r
RULE=r.REG.with_name('reglas.jsonl')
POLICY=dict(version='2026-27-papel-1',casa='bet365',modelo='V2_cal',unidad=1,evMayor=.05,
    mercado='última terna por casa antes del inicio, sin margen, mediana por signo renormalizada',
    entrada='Última conocida al fijar la regla o primera actualización que supera el umbral. Mayor EV, desempate 1 X 2. Una sola entrada.',
    clv='cuota de entrada / cuota de cierre de la misma casa - 1, solo con actualización posterior',
    suerte=dict(cuotaMinima=4.0,evMayor=0.0,unidad=1,seleccion='misma regla de entrada, libro independiente'))

def policy(path=RULE,create=False):
    def check():
        rows=r.records(path)
        if len(rows)!=1 or rows[0]!=dict(POLICY,utc=rows[0]['utc']):
            raise ValueError('La política registrada no coincide. Se requiere una nueva versión.')
        return rows[0]
    if create:
        with r.lock(path):
            if not path.exists():r.append(path,[dict(POLICY,utc=r.iso(r.now()))])
            return check()
    return check() if path.exists() else None

def valid(base,cap):
    end=r.parse(base['inicio'])
    return (base['id']==cap['id'] and r.parse(cap['hora'])<=r.parse(cap['emitido'])<end)

def index(rows):
    caps=defaultdict(list)
    for row in rows:
        if row['tipo']=='captura':caps[row['id']].append(row)
    return caps

def prices(b,caps):
    return sorted([c for c in caps if valid(b,c)],key=lambda c:r.parse(c['emitido']))

def stamp(c):
    return (r.parse(c['hora']),r.parse(c['emitido']))

def last(b,caps):
    out={}
    for c in prices(b,caps):
        name=c['casa'].strip().casefold()
        if name not in out or stamp(c)>=stamp(out[name]):out[name]=c
    return out

def market(closing):
    if not closing:return None
    def fair(odds):
        z=[1/x for x in odds]
        return [x/sum(z) for x in z]
    m=list(map(median,zip(*(fair(c['cuotas']) for c in closing.values()))))
    return [v/sum(m) for v in m]

def entry(base,caps,rule,lucky=False):
    if not rule or 'V2_cal' not in base:return None
    v=base['V2_cal'];p=v['probabilidad']
    first=max(r.parse(rule['utc']),r.parse(v['emitido']),r.parse(base['emitido']))
    if first>=r.parse(base['inicio']) or not r.before(r.parse(v['emitido']),base['inicio']):return None
    conditions=rule['suerte'] if lucky else rule
    cutoff=conditions['evMayor']
    book=rule['casa'].casefold()
    # Una instantánea al activar la regla. Después se recorre el flujo de llegada.
    data=[c for c in prices(base,caps) if c['casa'].casefold()==book]
    snap=[c for c in data if r.parse(c['emitido'])<=first]
    candidates=([max(snap,key=stamp)] if snap else [])+[c for c in data if r.parse(c['emitido'])>first]
    prev=None
    for c in candidates:
        if prev and stamp(c)<=stamp(prev):continue
        prev=c
        opt=[(o*p[i]-1,i,o) for i,o in enumerate(c['cuotas']) if o>=conditions.get('cuotaMinima',1)]
        if not opt:continue
        value,i,o=max(opt,key=lambda x:(x[0],-x[1]))
        if value>cutoff+1e-12:
            return dict(id=base['id'],inicio=base['inicio'],entrada=r.iso(max(first,r.parse(c['emitido']))),
                        hora=c['hora'],casa=rule['casa'],signo='1X2'[i],probabilidad=p[i],cuota=o,ev=value,
                        unidad=conditions['unidad'],regla=rule['version'])
    return None

def settle(item,result,closing):
    i='1X2'.index(item['signo'])
    c=closing[item['casa'].casefold()]
    clv=None
    if r.parse(c['emitido'])>r.parse(item['entrada']) and r.parse(c['hora'])>r.parse(item['hora']):
        clv=item['cuota']/c['cuotas'][i]-1
    return dict(item,acierto=i==result,saldo=(item['cuota']*(i==result)-1)*item['unidad'],clv=clv)

def pending(rows,t,schedule=None):
    caps=index(rows);out=[]
    for k,b in r.wide(rows).items():
        if t>=r.parse(b['inicio']):continue
        if schedule is not None and schedule.get(tuple(b['partido']))!=b['inicio']:continue
        books=last(b,caps[k])
        lg,day,gw,h,a=b['partido']
        out.append(dict(inicioUTC=b['inicio'],liga=lg,jornada=gw,local=h,visita=a,
                        casas=len(books),bet365='sí' if 'bet365' in books else 'pendiente'))
    return sorted(out,key=lambda x:x['inicioUTC'])

def missing(rows,folder,clock,schedule=None):
    games=pending(rows,clock,schedule)
    todo=[g for g in games if not g['casas']]
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=folder,encoding='utf-8-sig',newline='',delete=False) as f:
        writer=csv.DictWriter(f,fieldnames=['inicioUTC','liga','jornada','local','visita','casas','bet365'])
        writer.writeheader();writer.writerows(todo)
    os.replace(f.name,folder/'sin_cuotas.csv')
    return len(games),len(todo)

if __name__=='__main__':
    print(policy(create=True))
    with r.lock(r.REG):print('Pendientes y sin cuota',missing(r.records(),r.HERE/'resultados',r.now(),r.calendar()))
