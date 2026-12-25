"""Una sola pasada hacia delante y evaluación de los mismos pares."""
from collections import Counter,defaultdict
from itertools import groupby
from pathlib import Path
import csv, json, tempfile
import numpy as np
from . import datos as d,modelo as model
from .. import registro as r, capas as c
from ..cuotas import score

FIELDS=('signo','top1','top3','loss1x2','lossMarcador','rps')
OUT=d.HERE/'resultado'
def serial(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')
def table(p,items):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        if items:
            writer=csv.DictWriter(f,fieldnames=list(items[0]))
            writer.writeheader();writer.writerows(items)
def by_order(g):
    return g.day,g.league,g.week,g.home,g.away
def identity(g):
    return dict(liga=g.league,fecha=g.day,jornada=g.week,local=g.home,visita=g.away)
def metrics(mat,prob,y):
    label=int(y[0]<y[1])-int(y[0]>y[1])+1
    ll,rps=score(prob,label)
    chosen=np.argmax(prob)
    top=c.leading(mat,3)
    return dict(zip(FIELDS,[int(chosen==label),int(top[0]==y),int(y in top),float(ll),float(-np.log(max(1e-15,mat[y]))),float(rps)]))
def render(mat,p):
    return dict(signo='1X2'[int(np.argmax(p))],p1=float(p[0]),px=float(p[1]),p2=float(p[2]),
                goles_local=float(mat.sum(axis=1)@c.AX),goles_visita=float(mat.sum(axis=0)@c.AX),
                marcadores=' / '.join(f'{i}-{j}' for i,j in c.leading(mat,3)))
def averages(arr):
    out=dict(n=len(arr))
    for i,k in enumerate(FIELDS):
        out[k]=float(arr[:,i].mean()) if len(arr) else None
        if i<3:out[k+'_n']=int(arr[:,i].sum())
    return out

def boot(blocks):
    delta=np.zeros((len(blocks),len(FIELDS)+1))
    for i,key in enumerate(sorted(blocks)):
        delta[i,:-1]=np.sum(blocks[key],axis=0)
        delta[i,-1]=len(blocks[key])
    rng=np.random.default_rng(20261224)
    res=[]
    for _ in range(100):
        chosen=delta[rng.integers(len(delta),size=(100,len(delta)))].sum(axis=1)
        res.append(chosen[:,:-1]/chosen[:,[-1]])
    low,high=np.quantile(np.vstack(res),[.025,.975],axis=0)
    return {k:[float(a),float(b)] for k,a,b in zip(FIELDS,low,high)}

def aggregate(rows):
    active=np.asarray([[x['v_'+f] for f in FIELDS] for x in rows],float)
    trial=np.asarray([[x['r_'+f] for f in FIELDS] for x in rows],float)
    delta=trial-active
    days=defaultdict(list)
    for x,change in zip(rows,delta):days[x['fecha']].append(change)
    return dict(n=len(rows),fechas=len(days),V2=averages(active),R2=averages(trial),
        diferencia=dict(zip(FIELDS,delta.mean(axis=0).tolist())),ic95=boot(days),
        gana_top3=int((delta[:,2]>0).sum()),pierde_top3=int((delta[:,2]<0).sum()),
        gana_1x2=int((delta[:,0]>0).sum()),pierde_1x2=int((delta[:,0]<0).sum()),
        cambio_top3=sum(set(x['v_marcadores'].split(' / '))!=set(x['r_marcadores'].split(' / ')) for x in rows),
        cambio_signo=sum(x['v_favorito']!=x['r_favorito'] for x in rows))

def groups(rows,field):
    output=[]
    for label,members in groupby(sorted(rows,key=lambda x:x[field]),key=lambda x:x[field]):
        data=list(members)
        for prefix,model_name in [('v_','V2'),('r_','R2')]:
            arr=np.array([[x[prefix+k] for k in FIELDS] for x in data])
            most=[max(x[prefix+t] for t in ['p1','px','p2']) for x in data]
            output.append({field:label,'modelo':model_name,**averages(arr),
                           'prob_favorito':float(np.mean(most)),'brecha_favorito':float(np.mean(most)-arr[:,0].mean())})
    return output

def as_record(g,ref,past,model_fit):
    # Los argumentos no incluyen las actas ni el resultado del objetivo.
    d.require(all(g.prior(x.game) for x in past),'Fuga de fecha o jornada')
    teams=g.sides
    forms=[];last=[]
    for side in teams:
        prev=[(x.game,x.squads[x.game.sides.index(side)]) for x in past if side in x.game.sides]
        forms.append(model.forms([xi for _,xi in prev]))
        last.append(len(prev))
    a=c.poisson(ref.mu);p=np.array(c.calibrated(ref.raw))
    b,q,n,u=model.predict(g,ref,forms,model_fit)
    d.require(np.isclose(q.sum(),1) and min(q)>=0 and np.isfinite(q).all(),'Terna inválida')
    meta=dict(**identity(g),corte_base=ref.through,ultimo_entrenamiento=max((x.game.day for x in past if x.base),default=''),
        previa_local=last[0],previa_visita=last[1],entrenamiento=sum(x.base is not None for x in past),
        jugadores_con_contraste=sum(t in teams for t,pid in model_fit),escenarios=n,pares_intensidades=u,
        modificado=int(np.max(np.abs(a-b))>1e-12 or np.max(np.abs(p-q))>1e-12),
        confianza=c.level(ref.raw),tramo=f'{min(9,int(max(p)*10))*10:02}–{min(9,int(max(p)*10))*10+10} %')
    for prefix,mat,pr in [('v_',a,p),('r_',b,q)]:
        for k,x in render(mat,pr).items():meta[prefix+('favorito' if k=='signo' else k)]=x
    return meta,(a,p,b,q),forms

def compare(meta,pair,y):
    a,p,b,q=pair
    return dict(meta,real=f'{y[0]}-{y[1]}',**{'v_'+k:v for k,v in metrics(a,p,y).items()},
                **{'r_'+k:v for k,v in metrics(b,q,y).items()})

def player_rows(g,forms,fit,seen):
    for i,(team,form) in enumerate(zip(g.sides,forms)):
        if not form.options:continue
        for pid,prob in sorted(form.starters.items()):
            row=fit.get((team,pid))
            yield dict(**identity(g),equipo=team,jugador=form.names[pid],id=pid,
                ventana=form.history,titularidades=form.counts[pid],
                clave=int(form.counts[pid]>=6 and prob>=.5),p_titular=prob,p_participar=form.usage[pid],
                titular_real=None if not seen else int(pid in seen[i].xi),
                estimable=int(row is not None),inicios_ajuste=row[2] if row else None,
                otros_ajuste=row[3] if row else None,ataque_log=row[4] if row else None,concesion_log=row[5] if row else None)

def walk(refs,final,sheets):
    grouped=defaultdict(list)
    for game in sorted(final,key=by_order):
        if game in sheets:
            grouped[game.league].append(d.Past(game,sheets[game],final[game],refs.get(game)))
    rows=[];players=[];matrix=[];prob=[];fits=[];new=0;seen_total=0
    for (date,lg,wk),fixtures in groupby(sorted(refs,key=by_order),key=lambda g:by_order(g)[:3]):
        games=list(fixtures)
        past=[x for x in grouped[lg] if games[0].prior(x.game)]
        fitted=model.fit(games[0],past)
        for (team,pid),(freq,pos,on,off,att,con) in fitted.items():
            fits.append(dict(liga=lg,fecha=date,jornada=wk,equipo=team,id=pid,puesto=pos,frecuencia=freq,
                        inicios=on,otros=off,ataque_log=att,concesion_log=con))
        for g in games:
            meta,pair,forms=as_record(g,refs[g],past,fitted)
            matrix.append(pair[2]);prob.append(pair[3])
            # Solo ahora se abre la etiqueta de prueba del partido.
            seen=sheets.get(g)
            if seen:
                for side,form in zip(seen,forms):
                    if form.options:
                        new+=len(set(side.xi)-form.names.keys());seen_total+=11
            players.extend(player_rows(g,forms,fitted,seen))
            rows.append(compare(meta,pair,final[g]))
    return rows,players,matrix,prob,fits,new,seen_total

def evaluate(out):
    from .. import variables
    refs,final,sheets,excluded=d.load()
    target_ids={r.gid(identity(g)) for g in refs}
    captures=[x for x in variables.archive() if x['id'] in target_ids]
    official={x['id'] for x in captures if x['variable']=='once'}
    absences={x['id'] for x in captures if x['variable']=='bajas'}
    d.require(not (official or absences),'Hay capturas nuevas. Revisar el corte antes de evaluar la cohorte histórica.')
    rows,players,matrix,prob,fits,new,seen_total=walk(refs,final,sheets)
    d.require(len(rows)==len(refs) and all(x['ultimo_entrenamiento']<x['fecha'] and x['corte_base']<x['fecha'] for x in rows),'Auditoría cronológica')
    d.require(all(min(x['inicios'],x['otros'])>=5 for x in fits),'Sin contraste')
    overall=aggregate(rows)
    changed=[x for x in rows if x['modificado']]
    recent=[x for x in rows if x['fecha']>='2026-11-01']
    d.require([overall['V2'][k+'_n'] for k in FIELDS[:3]]==[727,125,370],'No se reprodujo la referencia')
    d.require(abs(overall['V2']['loss1x2']-.9683610224784338)<1e-9 and abs(overall['V2']['lossMarcador']-3.086100009060799)<1e-9,'Verificar pérdidas')
    brier={}
    for label,subset in [('conocidos',players),('clave',[x for x in players if x['clave']])]:
        errors=[(x['p_titular']-x['titular_real'])**2 for x in subset if x['titular_real'] is not None]
        brier[label]=dict(n=len(errors),brier=float(np.mean(errors)) if errors else None)
    reasons=[k for k in ['loss1x2','lossMarcador'] if overall['diferencia'][k]>0]
    if overall['diferencia']['top3']<0:reasons.append('top3')
    report=dict(version=d.VERSION,corte=r.iso(r.now()),total=overall,cambian=aggregate(changed) if changed else None,
          noviembre=aggregate(recent),primera_fecha_con_cambio=min((x['fecha'] for x in changed),default=None),
          sin_cambio=len(rows)-len(changed),partidos_entrenables=sum(g in sheets for g in refs),
          sin_acta=len(excluded),titularidad=brier,titulares_fuera_ventana=new,titulares_evaluados=seen_total,
          con_once_oficial=len(official),bajas_nominales=len(absences),coeficientes=len(fits),jugadores_con_estimacion=len({(x['liga'],x['equipo'],x['id']) for x in fits}),
          max_escenarios=max(x['escenarios'] for x in rows),motivos=reasons,
          filtro='descartado' if reasons else 'supera el filtro histórico, pendiente de prueba limpia')
    table(out/'partidos.csv',rows);table(out/'jugadores.csv',players)
    table(out/'actas_excluidas.csv',excluded);table(out/'coeficientes.csv',fits)
    for f in ('liga','confianza','tramo','jornada'):table(out/(f+'.csv'),groups(rows,f))
    np.savez_compressed(out/'r2.npz',matriz=np.asarray(matrix),probs=np.asarray(prob),
        orden=np.array([r.gid(row) for row in rows]))
    serial(out/'resumen.json',report)
    return report

def main():
    if OUT.exists():raise SystemExit('R2.1 ya evaluada. Consultar resultado/resumen.json sin repetir la muestra.')
    with tempfile.TemporaryDirectory(dir=d.HERE) as t:
        tmp=Path(t)/'laboratorio';tmp.mkdir()
        report=evaluate(tmp)
        tmp.rename(OUT)
    print(json.dumps(report['total'],ensure_ascii=False))
    print(report['filtro'],report['motivos'])

if __name__=='__main__':main()
