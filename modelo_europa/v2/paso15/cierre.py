"""Sondeos privados prepartido. La publicación de cada lote es atómica."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import timedelta
from pathlib import Path
import csv,io,json,os,tempfile,time,uuid,urllib.request,threading
from . import registro as r, politica as pol, cuotas as q

CFG=r.HERE/'captura.json'
INDEX=r.REG.parent/'cruces_pre.json'
STATE=r.REG.parent/'monitor.json'
DAY=86400
SOURCE='https://site.api.espn.com/apis/site/v2/sports/soccer/'
def read(p):return json.loads(p.read_bytes())

def replace_status(p,x):
    # Solo cachés derivadas. Las capturas y los cierres nunca usan replace.
    with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=p.parent,delete=False) as f:
        json.dump(x,f,ensure_ascii=False,allow_nan=False)
    os.replace(f.name,p)

def directory():
    from . import datos_ciclo
    import previa_fuentes as pf
    games,_=r.source()
    _,matches=pf.index(games)
    with r.lock(r.REG):bases=r.wide(r.records())
    ids={}
    for k,b in bases.items():
        lg,d,w,h,a=b['partido']
        fx=matches.get((pf.TOUR[lg],d,h,a))
        if fx and r.parse(fx['kick'])==r.parse(b['inicio']):ids[k]=fx
    replace_status(INDEX,ids)
    return ids

def decimal(x):
    n=float(x)
    if not 100<=abs(n)<100000 or not n.is_integer():raise ValueError('Línea americana inválida')
    return round(1+(n/100 if n>0 else 100/(-n)),8)

def espn(doc,b,fx,t):
    if t>=r.parse(b['inicio']):raise ValueError('Cerrado')
    event=doc['header']['competitions'][0]
    status=event['status']['type']
    pair={x['homeAway']:str(x['team']['id']) for x in event['competitors']}
    if (status['state']!='pre' or status['name']!='STATUS_SCHEDULED' or status.get('completed')
        or str(event['id'])!=fx['id'] or len(event['competitors'])!=2
        or [pair['home'],pair['away']]!=fx['teams'] or r.parse(event['date'])!=r.parse(b['inicio'])
        or r.parse(fx['kick'])!=r.parse(b['inicio'])):raise ValueError('Revisar identidad, inicio o estado')
    out=[]
    for block in doc.get('pickcenter') or doc.get('odds') or []:
        try:
            provider=block['provider']
            if provider.get('name')!='DraftKings' or str(provider['id'])!='100':continue
            sides=[block[k] for k in ('homeTeamOdds','drawOdds','awayTeamOdds')]
            if [str(sides[i]['team']['id']) for i in (0,2)]!=fx['teams']:continue
            prices=[decimal(y['moneyLine']) for y in sides]
            quote=q.capture(b,dict(at=r.iso(t),odds=prices,book=provider['name']),t,'ESPN / DraftKings')
            # La ficha no comunica la hora de actualización de la casa.
            quote.update(reloj='observación local UTC',evento=fx['id'],ligaFuente=fx['code'])
            out.append(quote)
            break
        except (KeyError,ValueError,TypeError):continue
    return out

def fetch_event(b,fx):
    if not fx:return [],'sin cruce'
    if r.now()>=r.parse(b['inicio']):return [],'cerrado'
    try:
        url=SOURCE+fx['code']+'/summary?event='+fx['id']
        with urllib.request.urlopen(url,timeout=6) as f:doc=json.load(f)
        caps=espn(doc,b,fx,r.now())
        return caps,'ok' if caps else 'sin terna'
    except (ValueError,KeyError,IndexError,TypeError):return [],'revisar identidad'
    except OSError as e:return [],'HTTP '+str(getattr(e,'code','sin respuesta'))

def windows(b,now,seconds):
    delta=(r.parse(b['inicio'])-now).total_seconds()
    if delta<=0:return 'cerrado'
    return str(next((s for s in sorted(seconds) if delta<=s),'inicial'))

def scheduled(bases,done,t,seconds):
    out={}
    for k,b in bases.items():
        tag=windows(b,t,seconds)
        if (k,tag) not in done:out[k]=tag
    return out

def history():
    return {(x['id'],x['ventana']) for folder in r.ventanas() for x in r.records(folder/'intentos.jsonl')}

def snapshot(b,caps,t):
    if t<r.parse(b['inicio']):raise ValueError('Aún no se puede sellar el cierre')
    last=pol.last(b,caps)
    return dict(id=b['id'],inicio=b['inicio'],sellado=r.iso(t),casas=last,mercado=pol.market(last),
        antiguedadSeg={name:round((r.parse(b['inicio'])-r.parse(x['hora'])).total_seconds()) for name,x in last.items()})

def store_batch(folder,quotes,attempts,closes,bases,clock=r.now):
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder,prefix='.incompleto-') as tmp:
        p=Path(tmp)/'datos';p.mkdir()
        r.append(p/'cuotas.jsonl',quotes)
        r.append(p/'intentos.jsonl',attempts)
        r.append(p/'cierres.jsonl',closes)
        end=clock()
        if any(end>=r.parse(bases[x['id']]['inicio']) or not pol.valid(bases[x['id']],x) for x in quotes):
            raise ValueError('El lote cruzó el inicio')
        dest=folder/(r.iso(end).replace(':','').replace('.','')+'-'+uuid.uuid4().hex)
        p.rename(dest)
        return dest

def source_jobs(target,bases,ids,cfg):
    from . import datos_ciclo as dc
    folders={lg:f for f,lg in dc.actual.FOLDERS.items()}
    leagues={bases[k]['partido'][0] for k in target}
    index={tuple(bases[k]['partido']):k for k in target}
    results=defaultdict(list);status={}
    with ThreadPoolExecutor(4) as workers:
        feeds={workers.submit(q.source,folders[lg]):lg for lg in leagues}
        events={workers.submit(fetch_event,bases[k],ids.get(k)):k for k in target if cfg['espn']}
        for future in as_completed([*feeds,*events]):
            if future in events:
                k=events[future];caps,state=future.result()
                status[k]=state;results[k].extend(caps)
            else:
                lg=feeds[future]
                lines,state=future.result()
                status[lg]=state
                for key,ko,data in lines:
                    k=index.get(key)
                    if not k:continue
                    try:
                        if r.parse(ko)!=r.parse(bases[k]['inicio']):continue
                        results[k].append(q.capture(bases[k],data,r.now(),'Open Matchday'))
                    except (ValueError,TypeError,AttributeError):continue
    return results,status

def run_once(allow_index=True):
    cfg=read(CFG)
    if not cfg['activo'] or not r.flags()['cuotas']:return {}
    with r.lock(r.REG.parent/'sondeo.jsonl'):
        with r.lock(r.REG):bases=r.wide(r.records())
        now=r.now();todo=scheduled(bases,history(),now,cfg['segundos'])
        if not todo:return {}
        sched=r.calendar()
        ids=read(INDEX) if INDEX.exists() else {}
        active=[k for k,tag in todo.items() if tag!='cerrado' and sched.get(tuple(bases[k]['partido']))==bases[k]['inicio']]
        if allow_index and any(k not in ids for k in active):ids=directory()
        # Los eventos más próximos se consultan en lotes separados para no esperar por otras ligas.
        active.sort(key=lambda k:bases[k]['inicio'])
        jobs=[[]] if any(x=='cerrado' for x in todo.values()) else []
        for i in range(0,len(active),12):jobs.append(active[i:i+12])
        counts=Counter()
        for group in jobs:
            if group:
                items,states=source_jobs(group,bases,ids,cfg)
                keys=group
            else:
                items,states={},{}
                keys=[k for k in todo if todo[k]=='cerrado']
            with r.lock(r.REG):
                rows=r.records();caps=pol.index(rows);current=r.calendar()
                rejected=set(read(r.lotes()[-1]/'excluidos.json')) if r.lotes() else set()
                new=[];checks=[];closed=[]
                for k in keys:
                    b=bases[k];stamp=r.now();tag=todo[k];lg=b['partido'][0]
                    if tag=='cerrado':
                        if k not in rejected:closed.append(snapshot(b,caps[k],stamp))
                        checks.append(dict(id=k,ventana=tag,utc=r.iso(stamp),revision=k in rejected));continue
                    if stamp>=r.parse(b['inicio'])-timedelta(seconds=1):continue
                    if current.get(tuple(b['partido']))!=b['inicio'] or k in rejected:continue
                    def uid(x):return (x['casa'].casefold(),x['hora'],tuple(x['cuotas']))
                    have={uid(x) for x in caps[k]}
                    batch=[]
                    if states.get(k)!='revisar identidad':
                        for x in items[k]:
                            if uid(x) not in have and pol.valid(b,x):
                                batch.append(x);have.add(uid(x))
                    new+=batch
                    checks.append(dict(id=k,ventana=tag,utc=r.iso(stamp),espn=states.get(k),
                        openMatchday=states.get(lg),nuevas=len(batch),bet365=any(x['casa'].casefold()=='bet365' for x in batch)))
                if checks:store_batch(r.VENTANAS,new,checks,closed,bases)
                counts.update(intentos=len(checks),nuevas=len(new),cierres=len(closed))
        return dict(counts)

def watch():
    # Importaciones pesadas e indexación quedan fuera del proceso del servidor.
    import subprocess,sys
    while True:
        wait=12
        try:
            config=read(CFG)
            if not config['activo'] or not r.flags()['cuotas']:
                time.sleep(60);continue
            with r.lock(r.REG):
                bases=r.wide(r.records())
            t=r.now()
            todo=scheduled(bases,history(),t,config['segundos'])
            if todo:
                sched=r.calendar()
                todo={k:tag for k,tag in todo.items() if tag=='cerrado' or
                      sched.get(tuple(bases[k]['partido']))==bases[k]['inicio']}
            if todo:
                proc=subprocess.run([sys.executable,'-B','-m','modelo_europa.v2.paso15.cierre'],
                    cwd=r.MOD.parent,timeout=270,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                if proc.returncode:raise RuntimeError('Captura fallida')
            delta=[(r.parse(b['inicio'])-t).total_seconds() for b in bases.values() if t<r.parse(b['inicio'])]
            near=min(delta,default=DAY)
            wait=4 if near<=180 else 20 if near<=720 else 120
            if todo:wait=min(wait,4)
            replace_status(STATE,dict(utc=r.iso(r.now()),estado='activo',proximoChequeoSeg=wait,porRevisar=len(todo)))
        except Exception as exc:
            replace_status(STATE,dict(utc=r.iso(r.now()),estado='reintento',motivo=type(exc).__name__))
        time.sleep(wait)

if __name__=='__main__':print(run_once())
