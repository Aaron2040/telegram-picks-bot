"""Un lote privado por ejecución. El único destino de escritura es X13-C1."""
import argparse,os
from collections import Counter
from pathlib import Path
import numpy as np
from .. import registro as r,protocolo,diario
from ..corte_sellados import check,read,x5,atomic
from ..x73c.proyeccion import s,identity
from .medicion import VERSION,LIMIT,TARGETS,INDEX,report

HERE=Path(__file__).resolve().parent
HOME=HERE.parent/'x13/privado/x13c'
def source():
    return Path(os.environ['X13_ROOT']).resolve()/'modelo_europa/v2/paso15/privado'

def published():
    return next(path for path in sorted((source()/'jornadas').glob('20*'),reverse=True)
                if (path/'actualizacion.json').is_file())

def calendar(folder):
    rows=read(folder/'calendario.json')
    out={tuple(x[:-1]):x[-1] for x in rows}
    check(len(out)==len(rows),'Horario ambiguo')
    return out

def book_from_source():
    # Leer exclusivamente el archivo de bases y los lotes ya publicados.
    path=source()
    check(path!=r.REG.parent,'La fuente se debe mantener separada del ensayo')
    records=r.records(path/'registro.jsonl')
    for event in sorted((path/'jornadas').glob('20*/eventos.jsonl')):
        records.extend(r.records(event))
    data=r.wide(records)
    check(data,'Sin sellos V2')
    return data
MODEL_SHA='cc838e09c1076741fef874386333399a3cb1c46defd1d7c82fb8108020558ba2'

def fingerprint():
    names=['PROTOCOLO.md','medicion.py','seguimiento.py','../x73/especialistas.py',
           '../x73c/proyeccion.py','../x6/motor.py','../registro.py','../diario.py','tarea.py']
    return {name:x5.digest((HERE/name).read_bytes().replace(b'\r\n',b'\n')) for name in names}

def verify(home):
    check(s.digest(home/'modelos.json')==MODEL_SHA,'Paquete LC diferente')
    check(tuple(s.FIELDS[j] for j in INDEX)==TARGETS,'Campos incompatibles')
    cfg=read(home/'modelos.json')
    check(cfg['version']==VERSION and cfg['lightgbm']==s.lgb.__version__ and
          set(cfg['modelos'])==set(TARGETS),'Versión incorrecta')
    return cfg

def capacity():
    check(protocolo.PLACES==['R1.1','M1','X7.3-C1'],'Revisar plazas')
    check((source()/'x73c/reserva.json').exists(),'Falta la reserva previa')
    states=protocolo.state(r.records(source()/'experimentos.jsonl'))
    check(all(k in protocolo.PLACES for k,v in states.items() if v=='retador'),'Hay otro retador')

def enroll(home):
    verify(home)
    capacity()
    path=home/'reserva.json'
    if not path.exists():
        x5.write_once(path,dict(version=VERSION,meta=LIMIT,plaza=4,utc=r.iso(r.now()),
            modelos=MODEL_SHA,codigo=fingerprint()))

def event(b):
    return (b['partido'][0],*b['partido'][2:])

def proof(b):
    return x5.proof([b[k] for k in ['id','partido','inicio','emitido','V2','V2_cal']])

def unchanged(row,b):
    check(row['v2_hash']==proof(b) and row['partido']==b['partido'] and b['inicio']==row['inicio']
          and row['V2']==b['V2']['estimacion'] and row['probabilidad']==b['V2_cal']['probabilidad']
          and row['marcadores']==b['V2']['marcadores'],'Cambió el sello base')
    expected=np.asarray(row['V2'],float)
    x=np.asarray(row['X13'],float)
    keep=[j for j in range(expected.shape[1]) if j not in INDEX]
    check(x.shape==expected.shape and np.array_equal(x[:,keep],expected[:,keep])
          and (x[:,INDEX]>=0).all() and np.isfinite(x[:,INDEX]).all(),'Combinación incorrecta')

def audit(home,book,cfg):
    used={}
    slots=set()
    for path in sorted((home/'lotes').glob('*.json')):
        batch=read(path)
        check(path.stem==x5.proof(batch),'Huella de lote incorrecta')
        for row in batch:
            k=row['id']
            check(k in book and k not in used and event(row) not in slots,'Par duplicado o sin V2')
            b=book[k]
            unchanged(row,b)
            issue=r.parse(row['emitido'])
            check(row['version']==VERSION and row['modelo']==MODEL_SHA and
                  r.parse(cfg['utc'])<=issue<r.parse(b['inicio']) and
                  r.parse(b['emitido'])<=r.parse(b['V2_cal']['emitido'])<=issue and
                  row['ultimo']<=b['V2']['hasta']<b['partido'][1],'Corte inválido')
            used[k]=row
            slots.add(event(row))
    check(len(used)<=LIMIT,'Cupo excedido')
    return used

def choose(book,used,calendar,pending,now):
    todo=[]
    notes=Counter()
    slots={event(b) for b in used.values()}
    for b in sorted(book.values(),key=lambda v:(r.parse(v['inicio']),v['id'])):
        if len(used)+len(todo)>=LIMIT:break
        game=tuple(b['partido'])
        if (b['id'] in used or event(b) in slots or not diario.due(now,r.parse(b['inicio']))
                or game[0] not in r.FOLDERS.values()):continue
        if game not in pending or game not in calendar or r.parse(calendar[game])!=r.parse(b['inicio']):
            notes['partido u horario por verificar']+=1
            continue
        cal=b.get('V2_cal')
        v=b.get('V2')
        if not (cal and v and cal['version']=='V2-T080' and v['version']=='V2-combinada-paso14'
                and v['hasta']<game[1] and r.parse(b['emitido'])<=r.parse(cal['emitido'])<=now):
            notes['sin V2 elegible']+=1
            continue
        todo.append(b)
        slots.add(event(b))
    return todo,notes

def inputs(data,key,cut):
    # Mismas columnas fijas de diez ligas incluso si alguna aún no inició.
    ids=sorted(k for k in data if k[0]<=cut and k[0]<key[0] and k[2]<key[2] and k[1]==key[1])
    check(ids and max(t[0] for t in ids)<key[0],'Falta historial anterior')
    teams=key[3:]
    check(all(any(t in k[3:] for k in ids) for t in teams),'Club sin historial válido')
    # Solo las filas de la liga objetivo intervienen en el perfil. Las demás
    # ligas aportan sus nombres para conservar el esquema de features().
    markers={}
    for k in data:
        if k[1]!=key[1] and k[0]<=cut and k[0]<key[0]:
            markers.setdefault(k[1],k)
    check(len(markers)==9,'Faltan ligas para reproducir las columnas')
    train=sorted(ids+list(markers.values()))
    X,cuts=s.features(train+[key],np.full(len(train)+1,2026),
            np.stack([data[k] for k in train]+[np.full_like(data[ids[0]],np.nan,dtype=float)]))
    check(cuts[-1][0]==ids[-1][0] and cuts[-1][1]<key[2],'Fuga en fecha o jornada')
    return X[-1],ids[-1][0],len(ids)

def make(todo,season,extras,models,now):
    check(season['season']=='2026/27','Cambio de temporada')
    records=season['games']+season['historial']
    data=season_data(records,extras,now)
    batch=[]
    for b in todo:
        v=b['V2']
        key=identity(dict(zip(('liga','fecha','jornada','local','visita'),b['partido'])))
        X,last,n=inputs(data,key,v['hasta'])
        mu=np.asarray(v['estimacion'],float).copy()
        for field,j in zip(TARGETS,INDEX):
            mu[:,j]=s.predict(models[field],X[None,:,j])[0]
        row=dict(id=b['id'],partido=b['partido'],inicio=b['inicio'],version=VERSION,modelo=MODEL_SHA,
                 v2_hash=proof(b),v2_utc=b['V2_cal']['emitido'],hasta=v['hasta'],ultimo=last,historial=n,
                 V2=v['estimacion'],X13=mu.tolist(),probabilidad=b['V2_cal']['probabilidad'],marcadores=v['marcadores'])
        unchanged(row,b)
        batch.append(row)
    return batch

def season_data(records,extras,now):
    out={}
    for g in records:
        if not (g.get('real') and g['liga'] in r.FOLDERS.values() and g['fecha']<now.date().isoformat()):continue
        key=identity(g)
        y=np.full((2,len(s.FIELDS)),np.nan)
        y[:,:10]=np.asarray(g['real'],float)[:,:10]
        extra=extras.get(g['key'])
        if extra:
            check(identity(extra)==key,'Identidad de posesión')
            val=(extra.get('posesion') or {}).get('real')
            if val is not None:y[:,10]=val
        if key in out:np.testing.assert_equal(y,out[key])
        out[key]=y
    return out

def commit(home,batch,previous,clock=r.now):
    if not batch:return
    union=list(previous.values())+batch
    check(len(union)<=LIMIT and len({x['id'] for x in union})==len(union)==len({event(x) for x in union}),
          'Duplicado o plaza agotada')
    stamp=clock()
    deadline=min(r.parse(v['inicio']) for v in batch)
    check(stamp<deadline,'Inicio alcanzado')
    sealed=[dict(v,emitido=r.iso(stamp)) for v in batch]
    x5.write_once(home/'lotes'/(x5.proof(sealed)+'.json'),sealed,deadline,clock)

def run(home=HOME,register=False,dry=False):
    with r.lock(home/'ejecucion'):
        if register:enroll(home)
        cfg=(dict(plaza=4,version=VERSION,meta=LIMIT,codigo=fingerprint(),modelos=MODEL_SHA,utc=r.iso(r.now()))
             if dry and not (home/'reserva.json').exists() else read(home/'reserva.json'))
        check(cfg['plaza']==4 and cfg['version']==VERSION and cfg['meta']==LIMIT and
              cfg['codigo']==fingerprint() and cfg['modelos']==MODEL_SHA,'Cambio de versión')
        book=book_from_source()
        used=audit(home,book,cfg)
        notes=Counter()
        batch=[]
        if len(used)<LIMIT and not (home/'PAUSA').exists():
            capacity()
            now=r.now()
            folder=published()
            check(folder is not None,'Falta entrega de V2')
            schedule=calendar(folder)
            if any(diario.due(now,r.parse(b['inicio'])) and k not in used for k,b in book.items()):
                season=read(folder/'temporada_2627.json')
                pending={r.ident(g) for g in season['games'] if g.get('real') is None}
                todo,notes=choose(book,used,schedule,pending,now)
                if todo:
                    package=verify(home)
                    models={k:s.lgb.Booster(model_str=t) for k,t in package['modelos'].items()}
                    extras=read(folder/'v2.json')['extras']
                    batch=make(todo,season,extras,models,now)
                    check(folder==published() and schedule==calendar(folder),'Cambió el calendario')
                    if not dry:
                        current=book_from_source()
                        for row in batch:unchanged(row,current[row['id']])
                        commit(home,batch,used)
                        used=audit(home,book,cfg)
        cache=read(source()/'finales_sellados.json')
        text,n=report(list(used.values()),cache,r.now(),notes)
        if not dry:
            if len(used)==LIMIT:
                closed=home/'cupo_cerrado.json'
                if closed.exists():check(read(closed)['huella']==x5.proof(used),'Cambió la cohorte cerrada')
                else:x5.write_once(closed,dict(utc=r.iso(r.now()),total=len(used),huella=x5.proof(used)))
            atomic(home/'SEGUIMIENTO.md',text)
        print(VERSION,'ensayo' if dry else 'registro','nuevos',len(batch),'sellados',len(used),'finales',n,
              'incidencias',dict(notes))
        return batch

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    flags=cli.add_mutually_exclusive_group()
    flags.add_argument('--ensayo',action='store_true')
    flags.add_argument('--inscribir',action='store_true')
    args=cli.parse_args()
    run(register=args.inscribir,dry=args.ensayo)
