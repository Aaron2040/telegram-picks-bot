"""Un lote por ejecución. Lanzar desde la raíz con python -m modelo_europa.v2.paso15.jornada."""
import csv,json,io,os,sys,tempfile,uuid,urllib.request
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
from pathlib import Path
from . import registro as r, politica as pol, cuotas as q, capas, puntuacion as met
from . import datos_ciclo as dc

def save(p,x):
    with p.open('x',encoding='utf8') as f:
        json.dump(x,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        f.flush();os.fsync(f.fileno())

def batches():
    return r.lotes()

def latest():
    dirs=batches()
    return dirs[-1] if dirs else None

def atomic(base,writer):
    base.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base,prefix='.trabajo-') as tmp:
        partial=Path(tmp)/'paquete'
        partial.mkdir()
        writer(partial)
        name=r.iso(r.now()).replace(':','').replace('.','')+'-'+uuid.uuid4().hex
        dest=base/name
        partial.rename(dest)
        return dest

def prepare(games,v,previous,sched,tmp,clock=r.now):
    if not r.flags()['registro']:return []
    if not r.flags()['calibrar']:raise ValueError('La política requiere V2 calibrada')
    path=tmp/'eventos.jsonl'
    known=r.wide(previous)
    candidates=[g for g in games if g.get('real') is None and r.ident(g) in sched and r.gid(g) not in known]
    ready={r.gid(g):g['hibrido'] for g in candidates if g.get('hibrido') and g['hibrido']['hasta']<g['fecha']}
    r.freeze(candidates,v,sched,path,clock)
    r.extend('H_habitual',lambda row:r.prediction(ready[row['id']],'Hibrido-habitual-2627') if row['id'] in ready else None,path,clock)
    r.extend('V2_cal',lambda b:dict(version='V2-T080',original=b['V2']['probabilidad'],
                probabilidad=capas.calibrated(b['V2']['probabilidad'])),path,clock)
    out=r.records(path)
    if any('V2_cal' not in b for b in r.wide(out).values()):raise ValueError('Corte UTC durante el lote')
    return out

def capture_prices(rows,remote,sched,clock=r.now):
    known={tuple(b['partido']):b for b in r.wide(rows).values()}
    def key(o):return o['id'],o['casa'].lower(),o['hora'],tuple(o['cuotas'])
    existing={key(c) for c in rows if c['tipo']=='captura'}
    batch=[]
    for fixture,ko,data in remote:
        b=known.get(fixture)
        if not b or sched.get(fixture)!=b['inicio']:continue
        try:
            if r.parse(ko)!=r.parse(b['inicio']):continue
            c=q.capture(b,data,clock(),'Open Matchday')
        except (ValueError,TypeError,AttributeError):continue
        if key(c) not in existing:
            batch.append(c);existing.add(key(c))
    return batch

def write_batch(tmp,source,odds,advisories,games,v,*,scored=None):
    rows=r.records();clock=r.now()
    sched,final,exclude,review=dc.verify(source,r.wide(rows),clock)
    prev=latest()
    if prev:
        old=json.loads((prev/'finales.json').read_bytes())
        for k,y in old.items():
            if k not in final or list(final[k])!=y:raise ValueError('Se retiró o cambió un resultado validado. Revisar '+k)
    rule=pol.policy()
    if rule is None:raise ValueError('Sin regla de papel registrada')
    # Solo se evalúan entradas que existían antes del lote.
    if scored is not None:
        if scored[:2]!=(final,exclude):raise ValueError('Cambió la validación durante la actualización')
        report=scored[2]
    else:
        report=met.report(rows,final,rule,exclude,clock)
    extra=prepare(games,v,rows,sched,tmp)
    prices=capture_prices(rows+extra,odds,sched)
    r.append(tmp/'eventos.jsonl',prices)
    allrows=rows+extra+prices
    games_by_id=r.wide(allrows)
    if not len(games_by_id)==len(r.wide(rows))+len(r.wide(extra)):raise ValueError('Emisión duplicada')
    now=r.now()
    if any(not r.before(now,b['inicio']) for b in r.wide(extra).values()):raise ValueError('Cambió la fecha UTC')
    # Los aciertos ya calculados quedan intactos. Solo cambian las entradas pendientes.
    caps=pol.index(allrows)
    entries=[x for x in report['entradas'] if 'saldo' in x]
    for k,b in games_by_id.items():
        if k in exclude or k in final:continue
        item=pol.entry(b,caps[k],rule)
        if item:entries.append(item)
    report.update(entradas=entries,papel=met.account(entries))
    n,missing=pol.missing(allrows,tmp,now,sched)
    uncovered=sorted([list(k) for k,t in sched.items() if r.parse(t)>now and
        r.gid(dict(zip(('liga','fecha','jornada','local','visita'),k))) not in games_by_id],key=lambda k:k[1])
    report['avisos']+=[f'{n} partidos emitidos pendientes, {missing} sin cuota de ninguna casa.',
        f'{len(extra) and len(r.wide(extra))} emisiones nuevas, {len(prices)} ternas nuevas.',
        f'{len(uncovered)} partidos de calendario sin pareja de pronósticos disponible. Consultar pendientes_emision.json.',
        f'{len(exclude)} casos excluidos o en revisión.']+advisories+review
    save(tmp/'pendientes_emision.json',uncovered)
    differences=dc.changes(sched)
    report['avisos'].append(f'{len(differences)} diferencias de calendario local tras unificar los nombres. Consultar cambios.json.')
    save(tmp/'cambios.json',differences)
    save(tmp/'fuente.json',source)
    save(tmp/'finales.json',final)
    save(tmp/'excluidos.json',sorted(exclude))
    save(tmp/'calendario.json',[[*k,t] for k,t in sched.items()])
    from . import variables
    cov=variables.collect(tmp,allrows,sched,games,source,report['avisos'])
    report['cobertura']=cov
    counts=defaultdict(Counter)
    for k,b in games_by_id.items():
        if sched.get(tuple(b['partido']))!=b['inicio'] or r.parse(b['inicio'])<=now:continue
        league=b['partido'][0];houses=pol.last(b,caps[k])
        counts[league].update(pendientes=1,conCuotas=int(bool(houses)),conBet365=int('bet365' in houses),varias=int(len(houses)>1))
    report['casas']=dict(counts)
    save(tmp/'cobertura.json',cov)
    save(tmp/'pendientes.json',[dict(id=k,partido=b['partido'],inicio=b['inicio']) for k,b in games_by_id.items()
        if tuple(b['partido']) in sched and now<r.parse(b['inicio'])])
    from . import protocolo
    protocolo.process(tmp,allrows,final,exclude,report)
    from . import suerte
    libro=suerte.build(allrows,final,exclude,rule,now)
    save(tmp/'suerte.json',libro)
    report['suerte']=libro['resumen']
    save(tmp/'reporte.json',report)
    (tmp/'reporte.md').write_text(met.markdown(report),encoding='utf8')
    for x in extra:
        if x['tipo']=='base' and not r.before(r.now(),x['inicio']):raise ValueError('Se cruzó el límite de emisión')
    for item in r.records(tmp/'retadores.jsonl'):
        if item.get('partido') and r.now()>=r.parse(games_by_id[item['partido']]['inicio']):
            raise ValueError('Se cruzó el inicio de un retador')
    if any(r.now()>=r.parse(games_by_id[x['id']]['inicio']) for x in prices):raise ValueError('Se cruzó el inicio')

def run():
    with r.lock(r.REG.parent/'jornada.jsonl'):
        source,prices,alerts=dc.download(r.flags()['cuotas'])
        games,v=r.publicado()
        with r.lock(r.REG):
            dest=atomic(r.LOTES,lambda tmp:write_batch(tmp,source,prices,alerts,games,v))
    rep=json.loads((dest/'reporte.json').read_bytes())
    print(dest/'reporte.md')
    print('Puntuados',rep['globales']['V2']['n'],rep['papel'])
    print(*rep['avisos'][:6],sep='\n')
    return dest

if __name__=='__main__':run()
