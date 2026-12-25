"""Aplicación de Ajustado móvil + copas. Los aciertos nunca intervienen en las simulaciones."""
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import csv,json
import numpy as np
import actual as a
import temporada as t
import sim_temporada as run
import previa_fuentes as pf
import previa_equipos as teams
import previa_sim as engine
import indicadores as ind
import hibrido as h
from jornadas import STATS

def valid(g,item):
    return not any(k==item['stat'] and item['side'] in (s,2) for s,k,*_ in g.get('acta',{}).get('differences',[]))

def counts(games):
    tally=np.zeros((10,3),int)
    total=np.zeros(3,int)
    all_ok=0
    for g in games:
        p=g['movil']
        for events,featured in ((p['cantidades'],True),(p['desglose'],False)):
            for e in events:
                if not valid(g,e):continue
                actual=ind.observed(g['real'],e)
                row=total if featured else tally[e['stat']]
                row+=[1,actual==e['option'],ind.meets(actual,e)]
        all_ok+=int(all(valid(g,e) and ind.observed(g['real'],e)==e['option'] for e in p['desglose']))
    report=h.score(games,'movil')
    report.update(lineas=int(total[2]),cantidad=int(total[0]),aciertos=int(total[1]),
                  celdas=tally.sum(axis=0).tolist(),porDato=tally.tolist(),pleno=all_ok)
    return report

def evaluate(data):
    games=sorted([g for g in data['games']+data['historial'] if g['real'] and g['jornada']>=2],key=lambda g:(g['fecha'],g['liga'],g['local']))
    assert all(g['movil']['hasta']<g['fecha'] and len(g['movil']['desglose'])==30 for g in games)
    def split(prop):
        groups=defaultdict(list)
        for g in games:groups[g[prop]].append(g)
        return {k:counts(v) for k,v in sorted(groups.items())}
    report=dict(temporada=counts(games),ligas=split('liga'),jornadas=split('jornada'),inicio=games[0]['fecha'],fin=games[-1]['fecha'],
                campos=STATS,lineas=ind.LINES)
    original=t.FOLDER/'antes.json'
    if original.exists():
        keys={t.identity(g) for g in json.loads(original.read_bytes())['games'] if g['real']}
        subset=[g for g in games if t.identity(g) in keys]
        if subset:report['anteriores']=counts(subset)
    t.FOLDER.mkdir(exist_ok=True,parents=True)
    pf.write(t.FOLDER/'precision.json',report)
    with (t.FOLDER/'partidos.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Competición','Jornada','Día','Local','Visita','Datos hasta','Previos local','Previos visita','Pronósticos anteriores de entrenamiento','3 marcadores','Resultado','Acertó principal','Acertó top 3','Acertó top 5','Acertó 1X2','Cantidades acertadas de 3','Líneas acertadas de 3'])
        for g in games:
            m=g['movil']
            forecast=[str(e['local'])+'-'+str(e['visita']) for e in m['marcadores']+m['alternativas']]
            real='-'.join(str(x[0]) for x in g['real'])
            metrics=counts([g])
            w.writerow([g['liga'],g['jornada'],g['fecha'],g['local'],g['visita'],m['hasta'],*m['corteMovil']['equipo'],m['corteMovil']['entrenamiento'],' / '.join(forecast[:3]),real,*[metrics[k] for k in ('top1','top3','top5','signo','aciertos','lineas')]])
    with (t.FOLDER/'estadisticas.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Competición','Jornada','Día','Local','Visita','Equipo o partido','Acción','Cantidad exacta','Probabilidad exacta','Línea','Probabilidad línea','Real','Acierto cantidad','Acierto línea','En revisión'])
        for g in games:
            for e in g['movil']['desglose']:
                ok=valid(g,e)
                actual=ind.observed(g['real'],e)
                w.writerow([g['liga'],g['jornada'],g['fecha'],g['local'],g['visita'],[g['local'],g['visita'],'Total'][e['side']],STATS[e['stat']],e['option'],e['hits']/e['n'],('Más de ' if e['over'] else 'Menos de ')+str(e['line']),e['lineHits']/e['n'],actual,int(actual==e['option']) if ok else '',int(ind.meets(actual,e)) if ok else '',int(not ok)])
    data['validacionMovil']=report
    return report

def enrich(data,online=False,only=None,bases=None):
    games=data['games']+data['historial']
    targets=[g for g in games if not g.get('sinPrevia')]
    if only is not None:
        bases={t.identity(g):dict(medias=g['movil']['medias'],goles=[x[0] for x in g['movil']['estimacion']],hasta=g['movil']['hasta'],datos=g['movil']['corteMovil']) for g in targets}
    if bases is None:bases=t.bases(games)
    missing=[t.identity(g) for g in targets if t.identity(g) not in bases]
    if missing:raise ValueError(('Sin corte para encuentro',missing[:2]))
    tasks={t.identity(g):bases[t.identity(g)] for g in targets if only is None or g['key'] in only}
    predictions=run.compute(tasks)
    rows=[]
    owners={}
    for g,x,context in teams.inputs(data,online):
        key=t.identity(g)
        b=bases[key]
        with_cups=np.array(b['medias'])
        with_cups[:,0]=b['goles']
        temp=dict(g,key='g'+run.seed(key),estimacion=b['medias'],copas=dict(g['copas'],estimacion=with_cups.tolist(),hasta=b['hasta']))
        rows.append((temp,x,context))
        owners[key]=g
    if len(owners)!=len(targets):raise ValueError('Faltan equipos en la evaluación')
    recent=[]
    cutoff=min(g['fecha'] for g in data['games'] if g['real'])
    for temp,p in h.predictions(rows,cutoff):
        key=t.identity(temp)
        if key not in tasks:continue
        g=owners[key]
        p.update(predictions[key])
        p['key']='j'+run.seed(key)
        p['ensayo']['key']='x'+run.seed(key)
        p['corteMovil']=bases[key]['datos']
        g['movil']=p
        if not g.get('historico'):recent.append(p['ensayo'])
    with ThreadPoolExecutor(max_workers=3) as pool:
        for trial,result in zip(recent,pool.map(engine.summarize,recent)):
            trial.update(result)
    if only is not None:return
    played=[g for g in data['games'] if g['real']]
    data['revisionCantidades']['movil']=h.score(played,'movil')
    data['revisionJ2']=dict(corte=cutoff,configuraciones=len(h.GRID),simulaciones=engine.N,
          ensayo=h.score([dict(g,ensayo=g['movil']['ensayo']) for g in played],'ensayo'),
          directos=sum(g['movil']['previaXI']['referencia']['tipo']=='directo' for g in played),
          comunes=sum(g['movil']['previaXI']['referencia']['tipo']=='comunes' for g in played))
    return evaluate(data)['temporada']

if __name__=='__main__':
    path=a.OUT.with_name('base_actualizada_'+a.SEASON+'.json')
    data=json.loads(path.read_bytes())
    model=json.loads((t.FOLDER/'bases.json').read_bytes())
    if any(t.identity(g) not in model for g in data['games']):model=None
    print(enrich(data,bases=model),flush=True)
    pf.write(a.OUT.with_name('movil_'+a.SEASON+'.json'),data)
