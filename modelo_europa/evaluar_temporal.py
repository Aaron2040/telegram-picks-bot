"""Prueba temporal 2026/27. El objetivo del 90% no cambia la muestra ni el criterio de acierto."""
from pathlib import Path
from collections import Counter
import json,csv,math
import numpy as np
import actual as a
from contraste import rank,score_only
from contexto import Context
from fuentes_recientes import write
from entrenar import result

ROOT=a.OUT.parent
CUTOFF='2026-12-05'
FIELDS=['Goles','Remates','Al arco','Córners','Faltas','Amarillas','Expulsiones','Fuera de juego','Bloqueados','Paradas']
PLAYERS=['Remates','Al arco','Faltas cometidas','Amarillas','Asistencias','Faltas recibidas']

def source_report():
    rows=[]
    for f in a.FOLDERS:
        context=Context(f,a.CACHE/'contexto.json',a.read(f,'players'),a.identity)
        games={a.identity(f,r):r for r in a.read(f,'results') if np.isfinite(a.values(r)).all()}
        c=Counter()
        for k,r in sorted(games.items()):
            context.add(k,r)
            sides=[context.teams[t][-1] for t in k[1:]]
            versions=sides[0]['versions']
            def has(team):
                return any(0<(a.date.fromisoformat(k[0])-a.date.fromisoformat(d)).days<=10 and team in report['clubs'] for d,report in context.reports.items())
            c['finales']+=1
            c['xG']+=int(bool(versions))
            c['adicionales']+=int(len(versions)==1 and versions[0][2]=='XG Mind')
            c['onces']+=int(all(len(z['xi'])==11 for z in sides))
            c['sistemas']+=int(all(z['form'] and not z['inferred'] for z in sides))
            c['partesAmbos']+=int(all(has(t) for t in k[1:]))
            c['partesAlguno']+=int(any(has(t) for t in k[1:]))
        rows.append(dict(liga=a.FOLDERS[f],**c))
    return rows

def score(g,pred,seed,n):
    real=tuple(v[0] for v in g['real'])
    sim=score_only(pred,seed,n)
    top=a.top_scores(sim)
    probs=np.bincount(result(sim[:,:,0]),minlength=3)/n
    return dict(rank=rank(top,real),top=['%d-%d'%(v['local'],v['visita']) for v in top],
                signo=int(np.argmax(probs)==result(np.array(real))),mu=pred.tolist())

def aggregate(rows):
    summary=dict(n=len(rows),uno_uno=sum(r['real'][0][0]==r['real'][1][0]==1 for r in rows))
    for col in ['original','base100k','nuevo']:
        records=[r[col] for r in rows]
        summary[col]=dict(top1=sum(v['rank']==1 for v in records),top3=sum(v['rank']>0 for v in records),
                          signo=sum(v['signo'] for v in records),uno_uno=sum(v['top'][0]=='1-1' for v in records))
    gains=sum(r['original']['rank']==0 and r['nuevo']['rank']>0 for r in rows)
    losses=sum(r['original']['rank']>0 and r['nuevo']['rank']==0 for r in rows)
    paired=gains+losses
    summary.update(ganados=gains,perdidos=losses,p=min(1,2*sum(math.comb(paired,i) for i in range(min(gains,losses)+1))/2**paired))
    real=np.array([r['real'] for r in rows])
    forecast=np.array([r['nuevo']['mu'] for r in rows])
    original=np.array([r['original']['mu'] for r in rows])
    def measure(r,p):
        return dict(mae=round(float(abs(p-r).mean()),3),exactos=int((np.floor(p+.5)==r).sum()),n=len(p))
    stats=[]
    for j,label in enumerate(FIELDS):
        pair=measure(real[:,:,j].flatten(),forecast[:,:,j].flatten())
        tot=measure(real[:,:,j].sum(1),forecast[:,:,j].sum(1))
        before=measure(real[:,:,j].sum(1),original[:,:,j].sum(1)) if j<7 else None
        stats.append(dict(indicador=label,equipo=pair,total=tot,original=before))
    summary['stats']=stats
    summary['jugadores']=[]
    for j,label in enumerate(PLAYERS):
        values=[pair[j] for row in rows for pair in row['players'] if pair[j][1] is not None]
        if values:
            p,r,prior,median,chance=np.array([v if len(v)==5 else [v[0],v[1],v[0],np.floor(v[0]+.5),np.nan] for v in values]).T
            brier=float(np.nanmean((chance-(r>=1))**2))
            summary['jugadores'].append(dict(indicador=label,**measure(r,median),anterior=measure(r,np.floor(prior+.5)),
                   media=measure(r,p),brier=round(brier,4),mediaAnterior=measure(r,prior),maeCeros=round(float(r.mean()),3)))
    return summary

def csv_report(name,data):
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(data[0]),delimiter=';')
        w.writeheader();w.writerows(data)

def evaluate():
    ref=json.loads((ROOT/'referencia_top3_20261221.json').read_bytes())
    old={a.matchkey(g):g for g in ref['games'] if g['real'] is not None}
    a.REPORT_KEYS={(a.FOLDERS[f],*a.identity(f,r)) for f in a.FOLDERS for r in a.read(f,'results') if CUTOFF<=r['date']<=str(a.TODAY)}
    days,X,Y,queries,total=a.inputs()
    batch=[(x,g) for x,g in queries if g['real'] is not None and g['fecha']>=CUTOFF]
    import individual
    player_model=individual.panel(a,batch)
    import marcador
    goals=marcador.select(days,X,Y,CUTOFF,a.score_loss)
    print('Selección por fecha',goals,flush=True)
    stats=a.tune_stats(days,X,Y,CUTOFF,a.layout)
    base=a.baseline(days,X,Y,batch,old)
    details=[];flat=[]
    for g,pred,seed,trained in a.predict(days,X,Y,batch,[],stats,goals):
        before,rng,cut=next(base)
        k=a.matchkey(g)
        assert trained<g['fecha'] and cut<g['fecha']
        assert all(not p.get(key) or p[key]<g['fecha'] for p in g['contexto'] for key in ['through','formDate','report','published'])
        current=score(g,pred,seed,100000)
        standard=score(g,before,rng,10000)
        same=score(g,before,rng,100000)
        if k in old:
            assert old[k]['real']==[v[:7] for v in g['real']]
            assert standard['top']==['%d-%d'%(v['local'],v['visita']) for v in old[k]['marcadores']]
        item=dict(fecha=g['fecha'],liga=g['liga'],local=g['local'],visita=g['visita'],real=g['real'],corte=trained,
                  fijo=k in old,nuevo=current,original=standard,base100k=same,players=[p[2] for p in g['players']])
        details.append(item)
        flat.append(dict(liga=g['liga'],fecha=g['fecha'],local=g['local'],visitante=g['visita'],corte=trained,
            muestra='89' if k in old else 'adicional',real=' – '.join(str(v[0]) for v in g['real']),
            original=' | '.join(standard['top']),puesto_original=standard['rank'] or 'Fuera',
            nuevo=' | '.join(current['top']),puesto_nuevo=current['rank'] or 'Fuera',
            **{name+' '+key:value for j,name in enumerate(FIELDS) for key,value in
                [('previsto',round(float(pred[:,j].sum()),2)),('real',sum(v[j] for v in g['real']))]}))
    fixed=[r for r in details if r['fijo']]
    assert len(fixed)==len(old)==89
    fixed_result=aggregate(fixed)
    assert fixed_result['original']['top3']==29
    # El último duelo de cada equipo (sin duplicar los que comparten ambos clubes).
    last={}
    for row in sorted(details,key=lambda r:r['fecha']):
        for team in [row['local'],row['visita']]:last[(row['liga'],team)]=row
    latest={id(v):v for v in last.values()}
    report=dict(jugador=player_model,corte=CUTOFF,actualizado=str(a.TODAY),n_entrenables=len(days),finales=total,objetivo=.90,
                variantes=goals["configuraciones"],seleccion=goals["spec"],validacion=goals["n"],ajuste_goles=goals,estadisticas=stats,
                fijos=fixed_result,periodo=aggregate(details),ultimos=aggregate(list(latest.values())),
                porLiga={f:aggregate([row for row in details if row['liga']==f]) for f in a.FOLDERS.values() if any(row['liga']==f for row in details)},
                cobertura=source_report())
    csv_report('partidos_temporales.csv',flat)
    csv_report('fuentes_2627.csv',report['cobertura'])
    write(ROOT/'evaluacion_temporal.json',report)
    for item in ['fijos','periodo','ultimos']:
        print(item,{k:v for k,v in report[item].items() if k not in ('stats','jugadores')})
    print('Cobertura',sum(d['partesAmbos'] for d in report['cobertura']),sum(d['partesAlguno'] for d in report['cobertura']))
    print('MAE',[(s['indicador'],s['total']['mae'],s['original']['mae'] if s['original'] else None) for s in fixed_result['stats']])
if __name__=='__main__':evaluate()
