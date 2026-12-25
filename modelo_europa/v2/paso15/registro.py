"""Emisiones privadas y capturas inmutables. Una línea JSON por evento."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
from contextlib import contextmanager
from threading import RLock
from collections import defaultdict
import csv, json, os, sys, hashlib

HERE=Path(__file__).resolve().parent
MOD=HERE.parents[1]
CFG=HERE/'config.json'
REG=HERE/'privado'/'registro.jsonl'
LOTES=REG.parent/'jornadas'
VENTANAS=REG.parent/'ventanas'
def ventanas():
    return sorted(p for p in VENTANAS.glob('20*') if p.is_dir()) if VENTANAS.exists() else []

def lotes():
    return sorted(p for p in LOTES.glob('20*') if p.is_dir()) if LOTES.exists() else []

BASE=MOD/'salida/temporada_2627.json'
V2=HERE.parent/'paso14/resultados/panel.json'
FOLDERS=dict(zip('ENG ESP ITA GER FRA NED POR BEL TUR DEN'.split(),
    ['Premier League','LaLiga','Serie A','Bundesliga','Ligue 1','Eredivisie','Primeira Liga','Bélgica','Süper Lig','Superliga']))
MUTEX=RLock()
UTC=timezone.utc

def flags():
    cfg=json.loads(CFG.read_bytes())
    return {k:cfg.get(k) is True for k in ('registro','cuotas','calibrar','confianza','goles','simulacion','top3')}

def now():
    return datetime.now(UTC)

def iso(dt):
    if dt.tzinfo is None:raise ValueError('Falta zona horaria')
    return dt.astimezone(UTC).isoformat(timespec='microseconds').replace('+00:00','Z')

def parse(s):
    t=datetime.fromisoformat(s.replace('Z','+00:00'))
    if t.tzinfo is None:raise ValueError('Hora incompleta')
    return t.astimezone(UTC)

def ident(g):
    return tuple(g[k] for k in ('liga','fecha','jornada','local','visita'))

def gid(g):
    return hashlib.sha256(json.dumps(ident(g),ensure_ascii=False).encode()).hexdigest()[:32]

def entrega():
    # El cambio de nombre del directorio hace visibles registro y paneles a la vez.
    return next((p for p in reversed(lotes()) if (p/'actualizacion.json').is_file()),None)

def calendar():
    published_cycle=entrega()
    if published_cycle and published_cycle==lotes()[-1]:
        return {tuple(x[:-1]):x[-1] for x in json.loads((published_cycle/'calendario.json').read_bytes())}
    # Open Matchday almacena la hora con un desplazamiento fijo de +01:00.
    schedule=defaultdict(set)
    for file in (MOD/'datos/openmatchday_2627').glob('*_fixtures.csv'):
        lg=FOLDERS.get(file.name[:3])
        if not lg:continue
        with file.open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                try:
                    key=(lg,r['date'],int(r['gw']),r['home'],r['away'])
                    kickoff=datetime.strptime(r['date']+' '+r['time'],'%Y-%m-%d %H:%M')
                except (KeyError,ValueError,TypeError):continue
                schedule[key].add(iso(kickoff.replace(tzinfo=timezone(timedelta(hours=1)))))
    published={k:next(iter(v)) for k,v in schedule.items() if len(v)==1}
    commits=lotes()
    if commits:
        index={tuple(x[:-1]):x[-1] for x in json.loads((commits[-1]/'calendario.json').read_bytes())}
        return {k:t for k,t in published.items() if index.get(k)==t}
    return published

def before(t,start):
    return t.astimezone(UTC).date()<parse(start).date()

@contextmanager
def lock(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    with MUTEX,path.with_suffix('.lock').open('a+b') as f:
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX)
        try:yield
        finally:
            f.seek(0)
            if os.name=='nt':msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f,fcntl.LOCK_UN)

def records(path=REG):
    if not path.exists():return []
    with path.open('rb') as f:
        out=[]
        for line in f:
            if not line.endswith(b'\n'):raise ValueError('Registro incompleto. Revisar sin sobrescribir.')
            out.append(json.loads(line))
        if path==REG:
            for lote in lotes():out.extend(records(lote/'eventos.jsonl'))
            for ventana in ventanas():out.extend(records(ventana/'cuotas.jsonl'))
        return out

def append(path,rows):
    if not rows:return
    block=''.join(json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n' for row in rows)
    with path.open('ab') as f:
        f.write(block.encode('utf8'))
        f.flush()
        os.fsync(f.fileno())

def wide(rows):
    table={}
    for r in rows:
        if r['tipo']=='captura':continue
        k=r['id']
        target=table.setdefault(k,{})
        if r['tipo']=='base':
            if target:raise ValueError('Emisión previa duplicada')
            target.update(r)
        else:
            column=r['tipo']
            if column in target or not target:raise ValueError('Columna duplicada o sin base')
            target[column]=r['prediccion']|{'emitido':r['emitido']}
    return table

def prediction(r,ver):
    scores=r['marcadores']+r.get('alternativas',[])
    return dict(version=ver,probabilidad=r['probabilidad'],estimacion=r.get('medias',r['estimacion']),
                marcadores=scores[:5],hasta=r['hasta'])

def freeze(games,vrows,schedule,path=REG,clock=now):
    with lock(path):
        prev=wide(records(path));batch=[]
        for g in games:
            if g.get('real') is not None:continue
            k=gid(g);key=ident(g)
            if k in prev:continue
            t=clock()
            start=schedule.get(key)
            if not start or not before(t,start):continue
            h=g.get('movil');v=vrows.get(key)
            if not h or not v or max(h['hasta'],v['hasta'])>=g['fecha']:continue
            if max(h['hasta'],v['hasta'])>iso(t)[:10]:continue
            if v['corte']>g['fecha']:continue
            record=dict(tipo='base',id=k,partido=key,inicio=start,emitido=iso(t),version='base-2627-01',
                        H=prediction(h,'Hibrido-J2-2627'),V2=prediction(v,'V2-combinada-paso14'))
            batch.append(record);prev[k]=record
        append(path,batch)
        return len(batch)

def extend(tag,make,path=REG,clock=now):
    with lock(path):
        batch=[]
        for k,row in wide(records(path)).items():
            t=clock()
            if tag in row or not before(t,row['inicio']):continue
            pred=make(row)
            if pred is not None:
                batch.append(dict(tipo=tag,id=k,emitido=iso(t),prediccion=pred))
        append(path,batch)
        return len(batch)

def source():
    d=json.loads(BASE.read_bytes())
    m=json.loads(V2.read_bytes())
    assert d['season']==m['temporada']=='2026/27'
    return d['games']+d['historial'],{ident(v):v for v in m['juegos'].values()}

def publicado():
    lote=entrega()
    if not lote:return source()
    d=json.loads((lote/'temporada_2627.json').read_bytes())
    panel=json.loads((lote/'v2.json').read_bytes())
    return d['games']+d['historial'],{ident(x):x for x in panel['juegos'].values()}

def emit(games,v):
    if not flags()['registro']:return 0
    sched=calendar()
    ready={gid(g):g['hibrido'] for g in games if not g.get('real') and g.get('hibrido')
           and g['hibrido']['hasta']<g['fecha'] and ident(g) in sched}
    added=freeze(games,v,sched)
    extend('H_habitual',lambda row: prediction(ready[row['id']],'Hibrido-habitual-2627')
           if row['id'] in ready else None)
    return added

def run():
    return emit(*source())

if __name__=='__main__':print('Nuevas emisiones',run())
