"""Backtest de origen móvil por liga. Ejecutar python modelo_europa/jornadas.py."""
from dataclasses import dataclass
from collections import defaultdict, Counter
from datetime import date, timedelta
from pathlib import Path
import argparse, csv, hashlib, itertools, json, math
import numpy as np
import actual as data
from contexto import Context
from entrenar import simulate, result

STATS = ('Goles','Remates','Al arco','Córners','Faltas','Amarillas','Expulsiones',
         'Fueras de juego','Remates bloqueados','Paradas')
# Regularización en partidos equivalentes, semivida en jornadas, mezcla de ocasiones.
GRID = list(itertools.product((3.,7.,14.), (0.,5.), (0.,.4)))
STANDARD = GRID.index((7.,0.,.4))
META = ('equilibrado','sensible')

@dataclass
class Match:
    day: str
    home: str
    away: str
    week: int
    values: object
    row: dict
    round_source: str

    @property
    def key(self):
        return self.day,self.home,self.away

def previous(matches,week,cut):
    return [m for m in matches if m.week<week and m.day<cut and m.values is not None]

def calendar(league,all_future=False):
    fixtures=data.read(league,'fixtures')
    mapping={data.identity(league,r)[1:]:r['gw'] for r in fixtures if r.get('gw')}
    fixtures_by_pair={}
    games={}
    alternate={}
    for r in data.read(league,'results'):
        k=data.identity(league,r)
        if not f'{data.YEAR}-07-01'<=k[0]<=str(data.TODAY):continue
        if r.get('source')=='soccerway' and r.get('gw'):alternate[k]=int(r['gw'])
        y=data.values(r)
        if not np.isfinite(y).all() or np.any(y<0):continue
        raw=r.get('gw') or mapping.get(k[1:])
        if not raw:raise ValueError(f'Jornada desconocida {k}')
        if k in games and np.any(y[:,0]!=games[k].values[:,0]):raise ValueError(k)
        games[k]=Match(*k,int(raw),y,r,'resultados' if r.get('gw') else 'calendario')
    for k,j in alternate.items():
        if k in games and games[k].week!=j:
            games[k].week=j
            games[k].round_source='Soccerway'
    # En este corte algunos resultados aplazados quedaron etiquetados por la
    # semana natural. Exigir huecos de ambos clubes y duplicidad en el bloque.
    if data.SEASON=='2627' and league[:3] in ('DEN','BEL'):
        counts=defaultdict(Counter)
        for m in games.values():counts[m.week].update(m.key[1:])
        for m in sorted(games.values(),key=lambda z:z.key):
            if league.startswith('BEL'):
                original={'2026-09-02':3,'2026-09-03':3,'2026-11-04':9}.get(m.day)
            else:
                original=m.week-1 if date.fromisoformat(m.day).weekday()==0 else None
            if not original or original>=m.week or not counts[original]:continue
            clubs=m.key[1:]
            if any(counts[original][t] for t in clubs):continue
            if not all(counts[m.week][t]>=2 or (league.startswith('DEN') and
                    counts[m.week][t]==1 and m.week==max(counts)) for t in clubs):continue
            counts[m.week].subtract(clubs)
            counts[original].update(clubs)
            m.week=original
            m.round_source='inferida por calendario'
    # Puede haber partidos adelantados de una jornada todavía lejana.
    weeks=set(m.week for m in games.values())
    last=0
    while last+1 in weeks:last+=1
    seen=set(k[1:] for k in games)
    for r in fixtures:
        k=data.identity(league,r)
        if not (str(data.TODAY)<=k[0]<f'{data.YEAR+1}-07-01') or not r.get('gw'):continue
        if k[1:] in seen:continue
        j=int(r['gw'])
        if all_future or j<=last+1:fixtures_by_pair[k[1:]]=Match(*k,j,None,r,'calendario')
    return sorted(games.values(),key=lambda m:m.key), sorted(fixtures_by_pair.values(),key=lambda m:m.key), last

def design(matches,ids):
    # Intercepto, localía, potencia del equipo y concesión del adversario.
    x=np.zeros((2*len(matches),2+2*len(ids)))
    x[:,0]=1
    x[:,1]=np.tile([1.,-1.],len(matches))
    for i,g in enumerate(matches):
        for side,(team,opp) in enumerate(((g.home,g.away),(g.away,g.home))):
            if team in ids:x[2*i+side,2+ids[team]]=1
            if opp in ids:x[2*i+side,2+len(ids)+ids[opp]]=1
    return x

def fit_poisson(z,observed,w,penalty):
    # Un ajuste por indicador. La penalización evita inferir el nivel de
    # un club a partir de un solo resultado en el inicio del campeonato.
    center=np.maximum(np.average(observed,axis=0,weights=w),.01)
    theta=np.zeros((len(center),z.shape[1]))
    theta[:,0]=np.log(center)
    reg=center[:,None]*np.array([0.,20.]+[penalty]*(z.shape[1]-2))
    for _ in range(10):
        rates=np.exp(np.clip(theta@z.T,-7,6))
        grad=((rates-observed.T)*w)@z+theta*reg
        hessian=(z.T[None,:,:]*(rates*w)[:,None,:])@z
        idx=np.arange(z.shape[1])
        hessian[:,idx,idx]+=reg
        step=np.linalg.solve(hessian,grad[...,None])[...,0]
        theta-=np.clip(step,-1.,1.)
        if np.abs(step).max()<1e-6:break
    return theta

def chance_targets(history,obs,cut,versions):
    # Ocasiones al mismo nivel medio de gol de la liga. Sin xG previo,
    # se usa el volumen de remates y de tiros al arco y se registra el hueco.
    goals=obs[:,0].sum()
    rates=goals/np.maximum(1,obs[:,1:3].sum(0))
    quality=obs[:,1:3]@(.25*rates[0],.75*rates[1])
    n=0
    for i,m in enumerate(history):
        entries=versions.get(m.key,[])
        available=next((pair for day,pair,_ in entries if day<cut),None)
        if available is not None:
            quality[2*i:2*i+2]=available
            n+=1
    return quality,n

def candidates(history,targets,cut,versions,save=None):
    ids={name:i for i,name in enumerate(sorted({t for m in history for t in m.key[1:]}))}
    x=design(history,ids)
    q=design(targets,ids)
    y=np.vstack([m.values for m in history])
    chance,n=chance_targets(history,y,cut,versions)
    samples=np.column_stack([y,.6*y[:,0]+.4*chance])
    latest=max(m.week for m in history)
    age=np.repeat([latest-g.week for g in history],2)
    if save is not None:
        save.update(equipos=ids,coeficientes={},corte=cut,partidos=len(history),ultima_jornada=latest)
    predictions=[]
    for pen,half,quality in GRID:
        if quality==0:
            w=np.exp2(-age/half) if half else np.ones(len(y))
            coefs=fit_poisson(x,samples,w,pen)
            if save is not None:save['coeficientes'][f'{pen:g}/{half:g}']=coefs.tolist()
            raw=np.exp(np.clip(q@coefs.T,-7,6)).reshape(len(targets),2,-1)
        pred=raw[:,:,:len(STATS)].copy()
        if quality:pred[:,:,0]=raw[:,:,-1]
        predictions.append(pred)
    return np.stack(predictions),n

def adjust(mu,sensitivity):
    # Un valor superior a uno amplifica las diferencias entre rivales.
    # Preservar las sumas antes de imponer coherencia entre los conteos.
    p=mu**sensitivity
    den=p.sum(-2,keepdims=True)
    p*=np.divide(mu.sum(-2,keepdims=True),den,out=np.ones_like(den),where=den>0)
    p[...,2]=np.minimum(p[...,1],p[...,2])
    p[...,0]=np.minimum(p[...,2],p[...,0])
    p[...,8]=np.minimum(p[...,8],p[...,1]-p[...,2])
    p[...,9]=p[...,::-1,2]-p[...,::-1,0]
    return p

def error_grid(forecast,observed):
    p=np.maximum(forecast,1e-8)
    return (p-observed*np.log(p)).mean(axis=1)

def choose(losses):
    if not losses:return np.full(len(STATS),STANDARD,dtype=int)
    # Solo errores fuera de muestra de jornadas anteriores ya finalizadas.
    totals=np.sum(losses,axis=0)
    # Pequeño margen de estabilidad cuando las alternativas están empatadas.
    totals[STANDARD]-=.05
    best=np.argmin(totals,axis=0)
    best[9]=best[2]
    return best

def evaluate(p,seed,n):
    sim=simulate(p,seed,n,goals_only=True)
    wins=np.bincount(result(sim[:,:,0]),minlength=3)/n
    ranks=data.top_scores(sim)
    best=[[m['local'],m['visita']] for m in ranks]
    # Resultado 1X2 y marcador más probable se calculan por separado.
    return dict(goles=best,prob_marcador=[m['veces']/n for m in ranks],
                signo=int(wins.argmax()),prob_signo=wins.tolist(),
                medias=p.round(6).tolist(),conteos=np.floor(p+.5).astype(int).tolist())

def walk(fixtures,future,last,versions,sensitivity=1.45,n=100000,save=None):
    predictions=[]
    losses={name:{} for name in META}
    groups=defaultdict(list)
    for game in fixtures+future:
        if game.week<2 or (game.values is not None and game.week>last):continue
        cut=min(game.day,str(data.TODAY+timedelta(days=1)))
        groups[game.week,cut].append(game)
    for (week,cut),group in sorted(groups.items()):
        history=previous(fixtures,week,cut)
        if not history:continue
        state={} if save is not None and any(m.values is None for m in group) else None
        rates,xg=candidates(history,group,cut,versions,state)
        if state is not None:save[f'{week}/{cut}']=state
        last_day=max(g.day for g in history)
        last_week=max(g.week for g in history)
        assert last_day<cut and last_week<week
        batch=[]
        for model,level in zip(META,(1.,sensitivity)):
            prior=[losses[model][g.key] for g in history if g.key in losses[model]]
            best=choose(prior)
            if state is not None:state[model]=dict(contraste=level,indices=best.tolist())
            adjusted=adjust(rates,level)
            for j,g in enumerate(group):
                pool=adjusted[:,j]
                p=pool[best,:,np.arange(len(STATS))].T
                p=adjust(p,1.)
                seed=int.from_bytes(hashlib.sha256('|'.join(g.key).encode()).digest()[:4],'big')
                output=evaluate(p,seed,n) if n else dict(medias=p.round(6).tolist())
                output['params']=best.tolist()
                if model==META[0]:
                    batch.append(dict(fecha=g.day,local=g.home,visita=g.away,jornada=week,
                         origen=g.round_source,limite=cut,ultima_fecha=last_day,ultima_jornada=last_week,
                         partidos=len(history),errores_previos=len(prior),xg=int(xg),
                         real=None if g.values is None else g.values.astype(int).tolist()))
                batch[j][model]=output
                if g.values is not None:losses[model][g.key]=error_grid(pool,g.values)
        predictions.extend(batch)
    return predictions

def inputs(league,all_future=False):
    history,future,last=calendar(league,all_future)
    ctx=Context(league,data.CACHE/'contexto.json',[],data.identity)
    versions={}
    for g in history:
        ctx.add(g.key,g.row)
        versions[g.key]=ctx.teams[g.home][-1]['versions']
    return history,future,last,versions

def tally(rows,model):
    y=np.array([r['real'] for r in rows])
    g=y[:,:,0]
    outcomes=result(g)
    picks=np.array([r[model]['signo'] for r in rows])
    probs=np.array([r[model]['prob_signo'] for r in rows])
    forecast=np.array([r[model]['medias'] for r in rows])
    integers=np.array([r[model]['conteos'] for r in rows])
    hit=[r[model]['goles'][0]==v for r,v in zip(rows,g.tolist())]
    top=[v in r[model]['goles'] for r,v in zip(rows,g.tolist())]
    joint=(integers[:,:,1:]==y[:,:,1:]).all((1,2)) & hit & (outcomes==picks)
    high=probs.max(1)>=.90
    return dict(n=len(rows),principal=sum(hit),tres=sum(top),signo=int(sum(outcomes==picks)),
                todo=int(joint.sum()),unos=sum(r[model]['goles'][0]==[1,1] for r in rows),
                local=int(sum(outcomes==0)),empate11=int(sum((g==1).all(1))),
                confianza90=int(high.sum()),aciertos90=int(sum(high & (outcomes==picks))),
                brier=round(float(((probs-np.eye(3)[outcomes])**2).sum(1).mean()),5),
                exactos=(integers==y).sum((0,1)).tolist(),
                mae=np.abs(forecast-y).mean((0,1)).round(4).tolist())

def write_csv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';')
        out.writeheader()
        out.writerows(rows)

def export(out,all_rows,sensitivity,n):
    rows=[r for r in all_rows if r['real'] is not None and 2<=r['jornada']<=16]
    summaries=[]
    for league in ['Todas']+list(data.FOLDERS.values()):
        sample=[r for r in rows if league=='Todas' or r['liga']==league]
        for week in [0]+sorted({r['jornada'] for r in sample}):
            block=[r for r in sample if week==0 or r['jornada']==week]
            if not block:continue
            for model in META:
                z=tally(block,model)
                line=dict(liga=league,jornada=week or '2-16',perfil=model)
                line.update({k:v for k,v in z.items() if k not in ('exactos','mae')})
                for field,hits,mae in zip(STATS,z['exactos'],z['mae']):
                    line[field+' aciertos por equipo']=hits
                    line[field+' error medio']=mae
                summaries.append(line)
    write_csv(out/'metricas.csv',summaries)
    flat=[]
    for r in all_rows:
        assert r['ultima_jornada']<r['jornada'] and r['ultima_fecha']<r['limite']<=r['fecha']
        for model in META:
            p=r[model]
            rec={k:v for k,v in r.items() if k not in (*META,'real')}
            rec.update(perfil=model,contraste=1. if model==META[0] else sensitivity,
                       marcador_real='-'.join(str(v[0]) for v in r['real']) if r['real'] else '',
                       resultado=['Local','Empate','Visitante'][p['signo']])
            for idx,s in enumerate(p['goles']):
                rec['marcador '+str(idx+1)]='-'.join(map(str,s))
                rec['probabilidad '+str(idx+1)]=p['prob_marcador'][idx]
            for side,club in enumerate(('local','visitante')):
                for i,field in enumerate(STATS):
                    rec[field+' '+club+' media']=p['medias'][side][i]
                    rec[field+' '+club+' real']=r['real'][side][i] if r['real'] else ''
            for i,field in enumerate(STATS):
                rec[field+' ajuste']=p['params'][i]
            flat.append(rec)
    write_csv(out/'partidos.csv',flat)
    write_csv(out/'parametros.csv',[dict(ajuste=i,regularizacion=k,semivida_jornadas=half or 'sin decaimiento',
                                    peso_ocasiones=q) for i,(k,half,q) in enumerate(GRID)])
    for model in META:
        print(model,tally(rows,model))
    print('J2',sum(r['jornada']==2 for r in rows),'J16',sum(r['jornada']==16 for r in rows),
          'por jugar',sum(not r['real'] for r in all_rows),'posteriores',sum(r['real'] is not None and r['jornada']>16 for r in all_rows))
    meta=dict(temporada=data.SEASON,corte=str(data.TODAY),simulaciones=n,sensibilidad=sensitivity,
              familias=GRID,indicadores=STATS)
    (out/'configuracion.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    template=Path(__file__).with_name('jornadas.html')
    if template.exists():
        content=json.dumps(dict(meta=meta,partidos=all_rows),allow_nan=False,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
        (out/'informe.html').write_text(template.read_text(encoding='utf8').replace('__JORNADAS__',content),encoding='utf8')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sensibilidad',type=float,default=1.45)
    parser.add_argument('--simulaciones',type=int,default=100000)
    parser.add_argument('--reporte',action='store_true',help='Reconstruye el informe a partir de los pronósticos guardados.')
    parser.add_argument('--salida',type=Path,default=data.OUT.parent/('jornadas_'+data.SEASON))
    args=parser.parse_args()
    out=args.salida
    out.mkdir(exist_ok=True,parents=True)
    if not 1<=args.sensibilidad<=2 or not 1000<=args.simulaciones<=1000000:
        parser.error('Usar sensibilidad de 1 a 2 y entre 1.000 y 1.000.000 de simulaciones.')
    if args.reporte:
        meta=json.loads((out/'configuracion.json').read_bytes())
        if meta['temporada']!=data.SEASON:raise ValueError('Cambió la temporada')
        args.sensibilidad=meta['sensibilidad']
        args.simulaciones=meta['simulaciones']
        data.TODAY=date.fromisoformat(meta['corte'])
    all_rows=[]
    for league,label in data.FOLDERS.items():
        path=out/(league[:3]+'.json')
        if args.reporte:
            rows=json.loads(path.read_bytes())
        else:
            saved={}
            rows=walk(*inputs(league),sensitivity=args.sensibilidad,n=args.simulaciones,save=saved)
            (out/(league[:3]+'_modelo.json')).write_text(json.dumps(saved,ensure_ascii=False,allow_nan=False),encoding='utf8')
            for r in rows:r['liga']=label
            temp=path.with_suffix('.tmp')
            temp.write_text(json.dumps(rows,ensure_ascii=False,allow_nan=False),encoding='utf8')
            temp.replace(path)
        all_rows.extend(rows)
        print(label,len(rows),flush=True)
    export(out,all_rows,args.sensibilidad,args.simulaciones)

if __name__=='__main__':
    main()
