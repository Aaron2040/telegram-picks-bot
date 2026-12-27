"""Cohorte T-24. El sello común conserva la hora y versión de cada fuente."""
from copy import deepcopy
import csv
from datetime import timedelta
import io
import json
import sys
from . import registro as r
from . import corte_sellados as c
from .corte_sellados import read, check, x5
from .auto.avisos import send

STORE=r.REG.parent/'diario'
HEALTH=STORE/'salud.json'
CSV=r.HERE/'SELLADOS.csv'
MODELS=('V2','Híbrido J2','R1.1','M1','X5.1','X5.2')
FIELDS=('liga','fecha','jornada','local','visita','inicio_utc','modelo','version','emision_utc',
        'lote_utc','ventana','p1','px','p2','principal','segundo','tercero','prev_local','prev_visita',
        'resultado','motivo','muestra','huella')

def due(now,start):
    return now < start <= now+timedelta(hours=25)

def x52(original,v2):
    pred=deepcopy(original)
    for a,b in zip(pred['estimacion'],v2['estimacion']):
        a[1]=b[1]
    pred['origen']['cantidades']['Remates']='V2'
    return pred

def success(path,now):
    c.atomic(path,json.dumps(dict(ok=r.iso(now))))

def watch(path,now,notify=send):
    with r.lock(path):
        if not path.exists():
            c.atomic(path,json.dumps(dict(desde=r.iso(now))))
        state=read(path)
        if not state.get('avisado') and now-r.parse(state.get('ok') or state['desde'])>=timedelta(hours=24):
            notify('LuckyGuy. Han pasado 24 h sin completar el seguimiento de pronósticos. Revisa LuckyGuy-Sellados.')
            c.atomic(path,json.dumps(dict(state,avisado=r.iso(now))))

def known():
    out={}
    for path in sorted((STORE/'lotes').glob('*.json')):
        batch=read(path)
        check(path.stem==x5.proof(batch),'Lote diario alterado')
        for item in batch:
            check(item['id'] not in out and r.parse(item['utc'])<r.parse(item['inicio']),'Duplicado o tardío')
            out[item['id']]=item
    return out

def assemble(b,rival,quote,special,now,legacy=False):
    start=r.parse(b['inicio'])
    utc=None if legacy else r.iso(now)
    item=dict(id=b['id'],partido=b['partido'],inicio=b['inicio'],utc=utc,modelos={},faltan={})
    def include(name,pred,issued,version):
        check(r.parse(issued)<start and r.parse(issued)<=now,'Emisión fuera de plazo')
        c.score(name,pred,[[0],[0]])  # valida terna y top 3
        item['modelos'][name]=dict(utc=issued,version=version,p=pred)
    check(c.eligible(b,start),'Base inválida')
    h=b.get('H')
    if h and h['hasta']<b['partido'][1]:
        include('Híbrido J2',h,b['emitido'],h['version'])
    cal=b.get('V2_cal')
    if cal and b['V2']['hasta']<b['partido'][1]:
        v=dict(b['V2'],probabilidad=cal['probabilidad'])
        include('V2',v,cal['emitido'],cal['version'])
    if rival and rival['partido']==b['partido'] and c.eligible(rival,start):
        include('R1.1',rival['panel'],rival['emitido'],rival['version'])
    if quote and list(quote['partido'])==b['partido'] and c.eligible(quote,start):
        check(r.parse(quote['captura'])<=r.parse(quote['emitido']),'Captura posterior')
        x5.price_inputs(quote)
        include('M1',quote['M1'],quote['emitido'],quote['M1']['version'])
        item['captura']=quote['captura']
    if special and special['partido']==b['partido'] and c.eligible(special,start):
        include('X5.1',special['prediccion'],special['emitido'],special['version'])
        if not legacy and 'V2' in item['modelos']:
            include('X5.2',x52(special['prediccion'],v),utc,'X5.2')
    for name in MODELS:
        if name not in item['modelos']:
            reason='Sin emisión previa compatible'
            if name=='M1':reason='Sin captura válida de 1X2 y 2,5 de dos casas'
            if name.startswith('X5.') and 'M1' not in item['modelos']:reason='Falta M1'
            if name=='X5.2' and legacy:reason='Partido iniciado antes del protocolo'
            item['faltan'][name]=reason
    return item

def collect(save=True):
    batches=known()
    base,rivals=x5.paired()
    agenda=r.calendar()
    finals=c.read(c.CACHE) if c.CACHE.exists() else {}
    quotes=x5.quotes()
    x5.audit(read(x5.SEAL))
    specials={g['id']:g for p in x5.BOOK.glob('*.json') for g in read(p)}
    now=r.now()
    pending={}
    archive={}
    for key,b in base.items():
        if key in batches:continue
        start=r.parse(b['inicio'])
        if start>now and not due(now,start):continue
        # Al entrar en el historial nacional desaparece del calendario de próximos.
        # Solo conservar una fila previa al protocolo si su acta confirma el inicio.
        scheduled=agenda.get(tuple(b['partido']))
        final=finals.get(key)
        archived=(scheduled is None and final and final.get('event') and
                  r.parse(final['start'])==start and start<r.parse(final['checked'])<=now)
        if scheduled!=b['inicio'] and not archived:
            print('Horario pendiente de validar',*b['partido'])
            continue
        q=quotes.get(tuple(b['partido']))
        args=(b,rivals.get(key),q,specials.get(key),now)
        if start<=now:
            archive[key]=assemble(*args,legacy=True)
        else:
            pending[key]=assemble(*args)
    if pending and save:
        batch=list(pending.values())
        x5.write_once(STORE/'lotes'/(x5.proof(batch)+'.json'),batch,min(r.parse(g['inicio']) for g in batch))
    return archive|batches|pending

def table(items,finals):
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(FIELDS)
    counts=c.Counter()
    rows=[]
    for key,item in sorted(items.items(),key=lambda it:(it[1]['inicio'],it[0])):
        start=r.parse(item['inicio'])
        result=finals.get(key)
        score=''
        if result and r.parse(result['start'])==start:
            score='-'.join(str(side[0]) for side in result['stats'])
        utc=item['utc']
        label=('anterior' if not utc else 'tardío' if start-r.parse(utc)<timedelta(hours=23) else 'T-24')
        for name in MODELS:
            rec=item['modelos'].get(name,{})
            pred=rec.get('p',{})
            if score and pred:counts[name]+=1
            stats=pred.get('estimacion') or [[v] for v in pred.get('medias',pred.get('goles',[]))]
            values=[json.dumps(dict(zip(c.LABELS,side)),ensure_ascii=False,allow_nan=False) for side in stats]
            top=[f"{m['local']}-{m['visita']}" for m in pred.get('marcadores',[])[:3]]
            rows.append([*item['partido'],item['inicio'],name,rec.get('version'),rec.get('utc'),utc,label,
                         *pred.get('probabilidad',['']*3),*(top or ['']*3),*(values or ['','']),score,
                         item['faltan'].get(name,''),None,x5.proof(item) if utc else ''])
    for row in rows:
        n=counts[row[6]]
        row[-2]=f'{n} muestra insuficiente' if n<300 else str(n)
        check(len(row)==len(FIELDS),'Formato de CSV')
        w.writerow(row)
    return buf.getvalue()

def capture(save=True):
    with r.lock(STORE/'ejecucion.json'):
        return collect(save)

if __name__=='__main__':
    if '--vigilar' in sys.argv:watch(HEALTH,r.now())
    else:
        items=capture('--ensayo' not in sys.argv)
        print(len(items),c.Counter(m for g in items.values() for m in g['modelos']))
