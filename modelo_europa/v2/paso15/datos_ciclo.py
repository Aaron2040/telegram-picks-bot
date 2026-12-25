"""Descarga pública y validación de identidad previa al cálculo de métricas."""
import csv,io,sys,urllib.request,time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
from . import registro as r,cuotas as q
sys.path.insert(0,str(r.MOD))
import actual
BASE=actual.BASE

def fetch(spec):
    folder,kind=spec
    url=BASE+folder+'/'+kind+'_2627.csv'
    for trial in range(3):
        try:
            with urllib.request.urlopen(url,timeout=15) as response:
                rows=list(csv.DictReader(io.StringIO(response.read().decode('utf-8-sig'))))
            if not rows or not {'date','time','gw','home','away'}<=rows[0].keys():raise ValueError('CSV incompleto '+folder)
            if kind=='fixtures' and not rows:raise ValueError('No consta el cierre oficial')
            if kind=='results':
                old=r.MOD/'datos/openmatchday_2627'/(folder+'_results.csv')
                if old.exists() and len(rows)<len(actual.records(old.read_bytes()))-2:raise ValueError('Retroceso de resultados '+folder)
            return rows
        except OSError:
            if trial==2:raise
            time.sleep(1+trial)

def download(prices=True):
    pairs=[(f,k) for f in actual.FOLDERS for k in ('results','fixtures')]
    with ThreadPoolExecutor(5) as pool:
        data=dict(zip(pairs,pool.map(fetch,pairs)))
        responses=list(pool.map(q.source,actual.FOLDERS)) if prices else []
    alerts=[];odds=[]
    for folder,(items,status) in zip(actual.FOLDERS,responses):
        if status!='ok':alerts.append('Open Matchday no devolvió cuotas para '+actual.FOLDERS[folder]+' ('+status+').')
        else:odds+=items
    return {f:{k:data[f,k] for k in ('results','fixtures')} for f in actual.FOLDERS},odds,alerts

def identity(folder,row):
    d,h,a=actual.identity(folder,row)
    if not h or not a or h==a:raise ValueError('Equipo inválido')
    day=datetime.strptime(d,'%Y-%m-%d')
    if not '2026-07-01'<=d<'2027-07-01':raise ValueError('Otra temporada')
    key=actual.FOLDERS[folder],d,int(row['gw']),h,a
    stamp=datetime.strptime(d+' '+row['time'],'%Y-%m-%d %H:%M')
    start=r.iso(stamp.replace(tzinfo=timezone(timedelta(hours=1))))
    return key,start

def verify(source,bases,t):
    by=defaultdict(set);sched={};final={};exclude=set();review=[]
    for folder,bundle in source.items():
        for kind in ['fixtures','results']:
            for row in bundle[kind]:
                try:key,start=identity(folder,row)
                except (ValueError,KeyError,TypeError):
                    review.append('Fila sin identidad u hora válida en '+folder);continue
                score=None
                if kind=='results':
                    try:
                        score=(int(row['ft_home']),int(row['ft_away']))
                        if min(score)<0 or row.get('ft_result') not in ('','HDA'[(score[0]<score[1])-(score[0]>score[1])+1],None):raise ValueError
                    except (TypeError,ValueError,KeyError):
                        review.append('Marcador pendiente o inconsistente '+str(key));continue
                    if r.parse(start)>=t:raise ValueError('Marcador recibido antes del inicio '+str(key))
                by[key[0],key[2],key[3],key[4]].add((key,start,score))
    for entries in by.values():
        if len(entries)!=1:continue
        key,start,score=next(iter(entries))
        if score is None:sched[key]=start
    for k,b in bases.items():
        lg,d,w,h,a=b['partido']
        candidates=by[lg,w,h,a]
        if len(candidates)!=1:
            exclude.add(k);review.append(f'{lg} {h} - {a} sin identidad única. Revisar aplazamiento.');continue
        key,start,score=next(iter(candidates))
        if key!=tuple(b['partido']) or r.parse(start)!=r.parse(b['inicio']):
            exclude.add(k);review.append(f'{lg} {h} - {a} cambió de fecha u hora. Se retiene la emisión original.');continue
        if score is not None:final[k]=score
        elif r.parse(start)+timedelta(hours=3)<t:review.append(f'{lg} {h} - {a} pendiente de resultado oficial.')
    return sched,final,exclude,review

def changes(sched):
    prior=defaultdict(set)
    for folder,lg in actual.FOLDERS.items():
        file=r.MOD/'datos/openmatchday_2627'/(folder+'_fixtures.csv')
        if not file.exists():continue
        for row in actual.records(file.read_bytes()):
            try:key,start=identity(folder,row)
            except (KeyError,ValueError,TypeError):continue
            prior[lg,key[2],*key[3:]].add(start)
    output=[]
    for (lg,d,w,h,a),start in sched.items():
        old=prior[lg,w,h,a]
        if old!={start}:
            output.append(dict(liga=lg,jornada=w,local=h,visita=a,anteriores=sorted(old),actual=start))
    return output
