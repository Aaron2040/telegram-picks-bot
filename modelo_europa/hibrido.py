"""Híbrido prepartido. Mezcla regularizada con validación progresiva por fecha y jornada."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date,datetime,timezone,timedelta
import json,sys
from pathlib import Path
import numpy as np
import actual as a
import previa_equipos as eq
import previa_fuentes as pf
import previa_sim as engine
from indicadores import observed
from duelo import summary

FOLDER=a.OUT.parent/('combinado_'+a.SEASON)
SCALE=np.array([1.40,12.,4.3,5.,12.])
# Peso de las alineaciones, peso de los cruces previos y penalización.
GRID=[(xi,rival,p) for xi in (0.,.35,.8) for rival in (0.,.5,1.) for p in (100.,420.)]

def predictions(samples,cutoff):
    # Solo las identidades de los titulares, el historial previo y las dos tasas base entran en X.
    games=[g for g,_,_ in samples]
    x=np.array([r[1] for r in samples])
    dates=np.array([date.fromisoformat(g['fecha']).toordinal() for g in games])
    rounds=np.array([g['jornada'] for g in games])
    leagues=np.array([g['liga'] for g in games])
    done=np.array([bool(g['real']) for g in games])
    y=np.array([g['real'] if g['real'] else np.zeros((2,10)) for g in games])[:,:,:5]
    base=np.array([engine.combined(g) for g in games])
    errors=((y-base[:,:,:5])/SCALE).clip(-2,2)
    # Cada fila de validación contiene la pérdida de pronósticos ya hechos, nunca la del objetivo.
    validation=np.zeros((len(games),len(GRID),5))
    tested=np.zeros(len(games),bool)
    frozen=date.fromisoformat(cutoff).toordinal()
    fitted={}
    for i,(g,xi,info) in enumerate(samples):
        when=dates[i]
        key=when,g['liga'],g['jornada'],bool(g['real'])
        if key not in fitted:
            mask=done&(dates<when)&((leagues!=g['liga'])|(rounds<g['jornada']))
            valid=mask&tested
            if g['real']:valid&=dates<frozen
            count=int(mask.sum())
            center=np.zeros(xi.shape[1])
            if count<100:
                betas={p:np.zeros((xi.shape[1],5)) for p in (100.,420.)}
            else:
                design=x[mask].reshape(-1,xi.shape[1])
                response=errors[mask].reshape(-1,5)
                weights=np.repeat(np.exp2((dates[mask]-when)/75),2)
                center=np.average(design,axis=0,weights=weights)
                design=design-center
                response=response-np.average(response,axis=0,weights=weights)
                cross=design.T*weights
                gram=cross@design
                xy=cross@response
                betas={p:np.linalg.solve(gram+p*np.eye(gram.shape[0]),xy) for p in (100.,420.)}
            # Las configuraciones con más errores previos pierden peso, sin eliminar desenlaces raros.
            cumulative=validation[valid].sum(axis=0)
            loss=(cumulative-cumulative.min(axis=0))/(1.8+np.sqrt(valid.sum())*.05)
            trust=np.exp(-np.minimum(loss,30))
            trust/=trust.sum(axis=0)
            fitted[key]=betas,trust,count,int(valid.sum()),center
        betas,trust,count,m,center=fitted[key]
        ref=info['referencia']
        edge=ref['ventaja']*(.10 if ref['tipo']=='directo' else .045)
        tilt=np.array([edge,-edge])[:,None]*[1.,.48,.65,.3,0.]
        delta={p:np.clip((xi-center)@b,-.2,.2) for p,b in betas.items()}
        original=base[i,:,:5]
        variants=np.array([np.maximum(.05,original+w*delta[p]*SCALE)*np.exp(f*tilt) for w,f,p in GRID])
        pred=base[i].copy()
        pred[:,:5]=(variants*trust[:,None,:]).sum(axis=0)
        pred=engine.reconcile(pred)
        if count>=100 and done[i]:
            # Desviación de Poisson para una cuenta por equipo, más el total del partido.
            target=y[i]
            def nll(mu,truth):
                return mu-truth*np.log(mu)
            value=nll(variants,target).mean(axis=1)
            value+=.5*nll(variants.sum(axis=1),target.sum(axis=0))
            validation[i]=value-value[0]
            tested[i]=True
        # La mezcla base se conserva como referencia. El ensayo de alineaciones se puede activar en su ficha.
        yield g,dict(key='h'+g['key'][1:],estimacion=base[i].tolist(),hasta=g['copas']['hasta'],
                     ensayo=dict(key='e'+g['key'][1:],estimacion=pred.tolist()),
                     entrenamiento=count,validacion=m,previaXI=info,
                     pesos=(np.array(GRID).T[:2]@trust).round(4).tolist())

def score(games,key):
    out=summary(games,key)
    n=hits=first=0
    for g in games:
        for j,e in enumerate(g[key]['cantidades']):
            ok=int(observed(g['real'],e)==e['option'])
            hits+=ok
            first+=int(j==0)*ok
            n+=1
    out.update(primero=first,cantidad=n,aciertos=hits)
    return out

def adjusted_quantities(data,only=None):
    # Cantidades y medias independientes del recálculo de marcadores. Igual semilla y muestra que Ajustado.
    for g in data['games']:
        p=g.get('hibrido')
        if not p or (only is not None and g['key'] not in only):continue
        mu=np.asarray(g['estimacion'],dtype=float)
        sample=engine.simulate(mu,int(g['key'][1:]),data['size'])
        p.update(cantidades=engine.rank_events(sample),desglose=engine.breakdown(sample),medias=g['estimacion'])
    played=[g for g in data['games'] if g.get('real') and 'hibrido' in g]
    metric=score(played,'hibrido')
    data['revisionCantidades']['hibrido']=metric
    return metric

def enrich(data,online=False,only=None):
    rows=eq.inputs(data,online)
    cutoff=min(g['fecha'] for g in data['games'] if g.get('real'))
    run=[]
    for g,p in predictions(rows,cutoff):
        if only is not None and g['key'] not in only:continue
        g['hibrido']=p
        if not g.get('historico'):
            run.extend([p,p['ensayo']])
    with ThreadPoolExecutor(max_workers=3) as ex:
        for p,s in zip(run,ex.map(engine.worker,[(m['key'],m['estimacion']) for m in run])):
            p.update(s)
    played=[g for g in data['games'] if g.get('real') and 'hibrido' in g]
    metric=adjusted_quantities(data,only)
    data['revisionHibrido']=dict(corte=cutoff,configuraciones=len(GRID),simulaciones=engine.N,
          ensayo=score([dict(g,ensayo=g['hibrido']['ensayo']) for g in played],'ensayo'),
          directos=sum(g['hibrido']['previaXI']['referencia']['tipo']=='directo' for g in played),
          comunes=sum(g['hibrido']['previaXI']['referencia']['tipo']=='comunes' for g in played))
    return metric

def write_report(data):
    import csv
    FOLDER.mkdir(exist_ok=True,parents=True)
    games=[g for g in data['games'] if g.get('real')]
    control=FOLDER/'control.json'
    if control.exists():
        basis=json.loads(control.read_bytes())
        if set(basis)=={g['key'] for g in games}:
            print('Base sin señales del once ni rivales',score([dict(g,control=basis[g['key']]) for g in games],'control'),flush=True)
    with (FOLDER/'evaluacion.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Fecha','Liga','Local','Visita','Alineación','Referencia','Casos','Datos anteriores','Partidos de entrenamiento',
                    'Marcadores por probabilidad','Marcador real','Acierto en cinco','Estadística','Equipo','Estimación','Probabilidad','Real','Acertó','Ensayo con once y rivales','Marcador en los tres','Ensayo en los tres'])
        for g in games:
            p=g['hibrido']
            xi=p['previaXI']
            ref=xi['referencia']
            scores=[str(s['local'])+'-'+str(s['visita']) for s in p['marcadores']+p['alternativas']]
            e1=p['ensayo']
            extra=[str(s['local'])+'-'+str(s['visita']) for s in e1['marcadores']+e1['alternativas']]
            truth='-'.join(str(r[0]) for r in g['real'])
            for e in p['cantidades']:
                v=observed(g['real'],e)
                w.writerow([g['fecha'],g['liga'],g['local'],g['visita'],xi['equipos'][0]['origen'],ref['tipo'],ref['n'],
                    p['hasta'],p['entrenamiento'],' | '.join(scores),truth,int(truth in scores),
                    ['Goles','Remates','Al arco','Córners','Faltas'][e['stat']],[g['local'],g['visita'],'Partido'][e['side']],
                    e['option'],e['hits']/e['n'],v,int(v==e['option']),' | '.join(extra),int(truth in scores[:3]),int(truth in extra[:3])])
    pf.write(FOLDER/'revision.json',dict(config=data['revisionHibrido'],modelos=data['revisionCantidades']))

def save_forecasts(data):
    # Separar siempre las predicciones emitidas de las reconstruidas. Una copia por fase y partido.
    out=FOLDER/'previas'
    out.mkdir(parents=True,exist_ok=True)
    now=datetime.now(timezone.utc)
    for g in data['games']:
        p=g.get('hibrido')
        if g.get('real') or not p:continue
        xi=p['previaXI']
        if not xi['inicio'] or now>=pf.parse(xi['inicio']):continue
        phase='titulares' if xi['captura'] else 'probable'
        path=out/(g['key']+'_'+phase+'.json')
        for prefix,profile in (('',p),('j2_',g.get('movil'))):
            if not profile:continue
            dest=path.with_name(prefix+path.name)
            if dest.exists():continue
            pf.write(dest,dict(guardado=now.isoformat(),fecha=g['fecha'],liga=g['liga'],
                  local=g['local'],visita=g['visita'],hibrido=profile))

def refresh_xi():
    stamp=a.OUT.stat().st_mtime_ns
    data=json.loads(a.OUT.read_bytes())
    _,fixtures=pf.index(data['games']+data['historial'])
    keys=set()
    for g in data['games']:
        if g['real'] or 'hibrido' not in g:continue
        fx=fixtures.get((pf.TOUR[g['liga']],*a.matchkey(g)[1:]))
        if not fx or not 0<(pf.parse(fx['kick'])-datetime.now(timezone.utc)).total_seconds()<=7200:continue
        saved=pf.lineup(fx,True)
        if saved and saved['when']!=g['hibrido']['previaXI']['captura']:keys.add(g['key'])
    if not keys:return
    enrich(data,only=keys)
    if data.get('validacionMovil'):
        import evaluar_temporada
        evaluar_temporada.enrich(data,only=keys)
    now=datetime.now(timezone.utc)
    if any(now>=pf.parse(g['hibrido']['previaXI']['inicio']) for g in data['games'] if g['key'] in keys):return
    if a.OUT.stat().st_mtime_ns!=stamp:return
    data.setdefault('ultimaCarga',stamp/1e9)
    pf.write(a.OUT,data)
    save_forecasts(data)
    print('Alineaciones actualizadas',len(keys),flush=True)

if __name__=='__main__':
    if '--onces' in sys.argv:
        refresh_xi()
        sys.exit(0)
    data=json.loads(a.OUT.read_bytes())
    print('Entrenamiento',enrich(data,online='--local' not in sys.argv),flush=True)
    print(data['revisionHibrido'],flush=True)
    write_report(data)
    pf.write(a.OUT.with_name('hibrido_'+a.SEASON+'.json'),data)
