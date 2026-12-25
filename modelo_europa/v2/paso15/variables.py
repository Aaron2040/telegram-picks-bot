"""Observaciones para investigación. No se importan desde los modelos."""
from . import registro as r, datos_ciclo as dc
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen
import json,sys,argparse
import copas,previa_fuentes as pf

FIELDS=('once','formacion','bajas','arbitro','declaracion','titulo','europa','descenso',
        'copas_entre_semana','posesion','ataques','bajas_recuento')
PREVIOUS={'posesion','ataques','titulo','europa','descenso','copas_entre_semana','bajas_recuento'}
MANUAL=r.REG.with_name('observaciones.jsonl')
def read(p):return json.loads(p.read_bytes())

def archive():
    out=r.records(MANUAL)
    for p in r.lotes():out+=r.records(p/'variables.jsonl')
    return out

def validate(b,field,value,source,now,through=None):
    if field not in FIELDS or not isinstance(source,str) or not source.strip():raise ValueError('Indica la variable y su fuente')
    if value is None or value=='' or value==[] or value=={}:raise ValueError('Valor ausente')
    if now>=r.parse(b['inicio']):raise ValueError('Partido cerrado')
    if field in PREVIOUS:
        if not through or date.fromisoformat(through)>=min(r.parse(b['inicio']).date(),now.date()):
            raise ValueError('Se exige un corte de datos anterior a la fecha de captura y del partido')
    if field=='declaracion':
        if not isinstance(value,dict) or not all(str(value.get(k,'')).strip() for k in ['autor','texto','enlace']):
            raise ValueError('Indica autor, texto y enlace')
        link=urlparse(value['enlace'])
        if link.scheme not in ('https','http') or not link.hostname:raise ValueError('Enlace inválido')
    if field in ('once','formacion','bajas'):
        if not isinstance(value,list) or len(value)!=2:raise ValueError('Falta un equipo')
        if field=='once' and not all(isinstance(x,list) and len(set(x))==11 and all(x) for x in value):raise ValueError('Se requieren 11 titulares por equipo')
        if field=='formacion' and not all(isinstance(x,str) and x.strip() for x in value):raise ValueError('Falta formación')
        if field=='bajas' and not all(isinstance(x,list) for x in value):raise ValueError('Se requieren dos listas de bajas confirmadas')
    return dict(id=b['id'],variable=field,valor=value,fuente=source,utc=r.iso(now),hasta=through)

def coverage(bases,obs):
    have=defaultdict(set)
    for x in obs:
        k=x['id']
        if k in bases and r.parse(x['utc'])<r.parse(bases[k]['inicio']):have[x['variable']].add(k)
    return {f:dict(n=len(have[f]),total=len(bases),porcentaje=round(100*len(have[f])/len(bases),2) if bases else None) for f in FIELDS}

def request(url):
    try:
        with urlopen(url,timeout=7) as res:return json.load(res)
    except (OSError,ValueError):return None

def rank_source(code):
    url='https://site.api.espn.com/apis/v2/sports/soccer/'+code+'/standings?season=2026'
    doc=request(url)
    try:
        if doc['season']['year']!=2026 or len(doc['children'])!=1:return None
        entries=doc['children'][0]['standings']['entries']
        ref={}
        for item in entries:
            label=(item.get('note') or {}).get('description','').lower()
            rank=int(next(v['value'] for v in item['stats'] if v['name']=='rank'))
            if label in ['champions league','europa league','conference league','uefa conference league','europa conference league']:
                ref['europa']=max(ref.get('europa',0),rank)
            if label=='relegation':ref['descenso']=min(ref.get('descenso',100),rank)
        return url,ref,len(entries)
    except (TypeError,ValueError,KeyError,StopIteration):return None

def league_history(source,t):
    log=defaultdict(list);points=defaultdict(lambda:defaultdict(int))
    for folder,pack in source.items():
        lg=dc.actual.FOLDERS[folder];seen=set()
        for item in sorted(pack['results'],key=lambda x:x['date']):
            d,h,a=dc.actual.identity(folder,item)
            if (d,h,a) in seen or d>=r.iso(t)[:10]:continue
            try:x,y=int(item['ft_home']),int(item['ft_away'])
            except (ValueError,KeyError,TypeError):continue
            seen.add((d,h,a))
            points[lg][h]+=3 if x>y else int(x==y)
            points[lg][a]+=3 if x<y else int(x==y)
            for team,side in [(h,'home'),(a,'away')]:
                log[lg,team].append((d,side,item))
    return log,points

def observe_pre(b,fx,put):
    if not fx or r.parse(fx['kick'])!=r.parse(b['inicio']):return
    url=pf.BASE+fx['code']+'/summary?event='+fx['id']
    doc=request(url)
    now=r.now()
    if not doc or now>=r.parse(b['inicio']):return
    try:
        comp=doc['header']['competitions'][0]
        if str(comp['id'])!=fx['id'] or comp['status']['type']['state']!='pre' or r.parse(comp['date'])!=r.parse(b['inicio']):return
        officials=(doc.get('gameInfo') or {}).get('officials') or []
        for off in officials:
            role=off.get('position') or {}
            if isinstance(role,dict) and role.get('displayName','').lower()=='referee' and off.get('displayName'):
                put(b,'arbitro',off['displayName'],url)
        cap=pf.capture(doc,fx,now)
        if cap:
            put(b,'once',[list(x.values()) for x in cap['starters']],url)
            teams={str(x['team']['id']):x.get('formation') for x in doc['rosters']}
            values=[teams[tid] for tid in fx['teams']]
            if all(isinstance(v,str) and v for v in values):put(b,'formacion',values,url)
    except (KeyError,ValueError,TypeError,IndexError):return

def collect(tmp,rows,sched,games,source,alerts,quick=False):
    allbase=r.wide(rows)
    t=r.now()
    pending={k:b for k,b in allbase.items() if tuple(b['partido']) in sched and sched[tuple(b['partido'])]==b['inicio'] and t<r.parse(b['inicio'])}
    previous=archive();batch=[]
    last={(x['id'],x['variable']):x for x in sorted(previous,key=lambda x:x['utc'])}
    def put(b,f,v,url,through=None):
        now=r.now()
        if now>=r.parse(b['inicio']):return
        item=validate(b,f,v,url,now,through)
        old=last.get((b['id'],f))
        if old and all(item[n]==old[n] for n in ('valor','fuente','hasta')):return
        batch.append(item)
    due=[b for b in pending.values() if 0<(r.parse(b['inicio'])-t).total_seconds()<=7200]
    if due:
        fx=pf.index(games)[1]
        for b in due:
            lg,d,_,h,a=b['partido']
            observe_pre(b,fx.get((pf.TOUR[lg],d,h,a)),put)
    if not quick:
        log,pts=league_history(source,t)
        cups=copas.read_cups(dc.actual,games)[0]
        codes={b['partido'][0] for b in pending.values()}
        with ThreadPoolExecutor(4) as pool:zones=dict(zip(codes,pool.map(rank_source,[pf.TOUR[x] for x in codes])))
        reports=read(dc.actual.CACHE/'complemento_ligas.json')['reports']
        reports['ENG']=read(dc.actual.CACHE/'contexto.json')['reports']
        folders={v:k for k,v in dc.actual.FOLDERS.items()}
        for b in pending.values():
            lg,d,w,h,a=b['partido'];folder=folders[lg]
            base=dc.BASE+folder+'/results_2627.csv'
            teams=(h,a)
            if not all(log[lg,z] for z in teams):continue
            for f,name in [('posesion','possession'),('ataques','attacks')]:
                stats=[[dict(fecha=day,valor=float(row[side+'_'+name])) for day,side,row in log[lg,z][-10:]
                        if (row.get(side+'_'+name) or '').replace('.','',1).isdigit()] for z in teams]
                if all(stats):put(b,f,stats,base,max(x['fecha'] for s in stats for x in s))
            current=pts[lg]
            ladder=sorted(current.values(),reverse=True)
            day=max(log[lg,z][-1][0] for z in current)
            put(b,'titulo',[ladder[0]-current[z] for z in teams],base,day)
            zone=zones.get(lg)
            if zone and len(current)==zone[2]:
                for f,rank in zone[1].items():
                    if 1<=rank<=len(ladder):
                        put(b,f,dict(puesto=rank,diferencia=[current[z]-ladder[rank-1] for z in teams]),base+' + '+zone[0],day)
            code=folder[:3];rep=reports.get(code,{})
            dates=[s for s,v in rep.items() if all(isinstance(v['clubs'].get(z),int) for z in teams)
                   and s<r.iso(t)[:10] and 0<(date.fromisoformat(d)-date.fromisoformat(s)).days<=10]
            if dates:
                s=max(dates)
                file='contexto.json' if code=='ENG' else 'complemento_ligas.json'
                put(b,'bajas_recuento',[rep[s]['clubs'][z] for z in teams],file+' / reports / '+code+' / '+s,s)
            recent=[[dict(fecha=day,copa=tour,rival=opp,dias=(date.fromisoformat(d)-date.fromisoformat(day)).days) for day,tour,opp,_ in cups.get(z,[])
                     if day<r.iso(t)[:10] and 1<=(date.fromisoformat(d)-date.fromisoformat(day)).days<=21
                     and date.fromisoformat(day).weekday() in (1,2,3)] for z in teams]
            if any(recent):put(b,'copas_entre_semana',recent,'Open Matchday / '+', '.join(sorted({x['copa'] for s in recent for x in s})),max(x['fecha'] for s in recent for x in s))
    r.append(tmp/'variables.jsonl',batch)
    return coverage(pending,previous+batch)

def manual(items):
    with r.lock(r.REG):
        bases=r.wide(r.records());sched=r.calendar()
        out=[]
        for x in items:
            b=bases[x['id']]
            if sched.get(tuple(b['partido']))!=b['inicio']:raise ValueError('Inicio sin confirmar')
            out.append(validate(b,x['variable'],x['valor'],x['fuente'],r.now(),x.get('hasta')))
        if any(r.now()>=r.parse(bases[x['id']]['inicio']) for x in out):raise ValueError('Cierre')
        r.append(MANUAL,out)
        return len(out)

def quick():
    with r.lock(r.REG):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            collect(Path(d),r.records(),r.calendar(),r.publicado()[0],{},[],True)
            r.append(MANUAL,r.records(Path(d)/'variables.jsonl'))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--guardar',type=Path)
    cli.add_argument('--onces',action='store_true')
    args=cli.parse_args()
    if args.guardar:print('Capturas',manual(read(args.guardar)))
    if args.onces:quick()
    print(coverage(r.wide(r.records()),archive()))
