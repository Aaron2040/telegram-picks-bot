"""Etapas 9, 13 y 14 en un proceso separado de los importadores del servidor."""
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

V = Path(__file__).resolve().parents[2]
ROOT = V.parents[1]
sys.path[:0] = [str(ROOT), str(V/'paso14')]
import combinar
import uefa as u
import novedades as nv
import datos
from modelo_europa.previa_sim import reconcile
from modelo_europa.v2.paso15 import registro as r, capas

BASE = V/'paso14/resultados/panel.json'
DAY = "2026-12-22"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def load(p):
    return json.loads(p.read_bytes())


def save(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',',':'),
                            default=lambda v:v.tolist()),encoding='utf8')


def guard():
    check(__debug__, "No se permite desactivar las verificaciones de Python")
    check((u.MEDIA_VIDA,u.RIDGE,u.PRIOR_NUEVO,u.VENTANA,u.PESO_REMATES,u.PESO_V2)==
          (365,12,.1,1100,.5,.75), "Cambió la configuración de goles")
    flags=r.flags()
    check(flags['calibrar'] and not flags['goles'] and not flags['top3'], "Cambió el perfil activo")


def step9(engine,m,cut,stat):
    g=m.panel
    base=g['movil']
    check(base['hasta']<cut<=m.day, "Corte del Híbrido")
    raw=engine.predict(m,cut)
    check(raw is not None, "Sin historial")
    blend=raw**u.PESO_V2*np.maximum(.05,np.asarray(base['estimacion'])[:,0])**(1-u.PESO_V2)
    mu=np.array(stat,float)
    mu[:,0]=blend
    est=reconcile(mu)
    return dict(nv.output(est[:,0]),estimacion=est.tolist(),corte=cut)


def closing(ms,games,hs,full,events,cut,engine):
    check(all(g.day<cut for g in games) and all(e['d']<cut for e in events),"Fecha fuera del corte")
    hfit=combinar.closing_h(u,games,hs,events,full,cut)
    latest={lg:max(g.week for g in games if g.league==lg) for lg in u.actual.FOLDERS.values()}
    from functools import lru_cache
    @lru_cache(None)
    def fit(lg,w):
        rates=u.v2_fit(engine,lg,u.day(cut),w,events)
        beta=hfit(lg,w) if w!=999 else hfit()
        check(rates['ultima']<u.day(cut),"Corte de UEFA")
        return rates,beta
    def probability(m):
        rates,beta=fit(m.league,m.week if latest[m.league]>=m.week else 999)
        features,_=u.copas.build_row(dict(m.panel,fecha=cut),full)
        mu=np.asarray(m.panel['movil']['medias'])[:,0]
        delta=features[:,0,:]@np.asarray(beta)
        hybrid=np.maximum(.1,mu+np.clip(delta,-.25,.25)*u.copas.SCALE[0])
        raw=u.v2_predict(rates,m.clubs)
        blend=raw**u.PESO_V2*hybrid**(1-u.PESO_V2)
        return (u.distribution(blend[None,:],False)@u.SIGN)[0].tolist()
    return probability


def replay(work):
    guard()
    u.OUT=work
    ms,games,vs,hs,national,old,full,events=u.inputs()
    check(len(games)==1320 and len(events)==324,'Muestra original')
    base=load(BASE)
    panel9=load(V/'paso9/resultados/panel.json')['juegos']
    aux={r.ident(row):row['V2']['estimacion'] for row in load(V/'paso8/resultados/previsiones_auditoria.json')}
    pending=statistics(ms,work)
    check(len(pending)==120,'Faltan estadísticas previas del paso 8')
    engine=u.Modelo(ms,2026)
    end=str(date.fromisoformat(DAY)+timedelta(days=1))
    forecast=closing(ms,games,hs,full,events,end,engine)
    h,_=u.train_h(games,np.asarray([x['medias'] for x in hs])[:,:,0],full,events,True)
    rates=u.train_v2(ms,games,vs,{'panel':np.array([x['estimacion'] for x in hs])[:,:,0],
                                  'uefa':h},events)
    probs=u.distribution(rates['uefa'],False)@u.SIGN
    hist={m.panel['key']:p.tolist() for m,p in zip(games,probs,strict=True)}
    with np.load(V/'paso13/resultados/modelos.npz',allow_pickle=False) as data:
        print('Paso 13',np.max(abs(data['V2_uefa_prob']-probs)),flush=True)
        check(np.array_equal(data['V2_uefa_prob'],probs),'Rama UEFA histórica distinta')
    counts=dict.fromkeys(['estimacion','marcadores','probabilidad','probabilidadUEFA','calibrada'],0)
    seen=set()
    for m in ms:
        if not m.panel or m.week<2:continue
        key=m.panel['key']
        before=panel9[key]
        target=base['juegos'][key]
        check(key not in seen and r.ident(m.panel)==r.ident(target),'Identidad del partido')
        seen.add(key)
        # Los cortes históricos del paso 8 son intocables. Para las previas
        # se ejecuta el mismo predictor de estadísticas que en producción.
        estimates=aux[r.ident(m.panel)] if m.score is not None else pending[key][0]
        rebuilt=step9(engine,m,min(m.day,end),estimates)
        for name in ('estimacion','marcadores','probabilidad'):
            counts[name]+=int(before[name]==rebuilt[name])
        p=hist[key] if m.score is not None else forecast(m)
        counts['probabilidadUEFA']+=int(p==target['probabilidad'])
        counts['calibrada']+=int(capas.calibrated(p)==capas.calibrated(target['probabilidad']))
        check(rebuilt['corte']==target['corte'] and all(before[k]==target[k] for k in ['estimacion','marcadores']),'Paso 14')
    print('Comparación exacta',counts,flush=True)
    check(len(seen)==len(base['juegos'])==1440 and min(counts.values())==1440,'La réplica no es exacta')
    return dict(corte=DAY,finalizados=len(hist),pendientes=len(seen)-len(hist),uefa=len(events),iguales=counts)

def statistics(ms,work):
    # El paso 9 hereda las otras nueve salidas del 8. Se usan los coeficientes ya guardados.
    from entrenar_siete import design_for
    # regularizar.run_grid aplica el peso seleccionado a las nueve estadísticas,
    # antes de sustituir los goles en el paso 9. No se vuelve a elegir el peso.
    frozen=load(V/'paso8/resultados/modelo_regularizado.json')
    weight=frozen['parametros'][1]
    check(frozen['hasta_exclusivo']=='2026-12-01' and weight==.30,'Mezcla de estadísticas distinta')
    nv.OUT=work
    d=nv.prepare_seven(ms)
    ids,_,features,prior=nv.statistics_history(ms)
    idx=np.array([ms[i].score is None and ms[i].week>=2 for i in ids])
    if not idx.any():return {}
    def predict_stats(step,code):
        model=load(V/f'paso{step}/resultados/modelo_v2.json')
        check(model['orden']==list(nv.MARKETS) and model['goles']['corte_exclusivo']==frozen['hasta_exclusivo'],
              'Origen de las estadísticas distinto')
        common=design_for(d,tuple(model['goles']['historial_puerta']),code)[ids]
        mu=np.zeros((len(ids),2,10))
        for col,name in enumerate(model['orden'][1:]):
            fit=model['estadisticas'][name]
            matrix=np.concatenate([common,features[:,:,col,:]],axis=2)
            mu[idx,:,col+1]=nv.predict(fit,matrix,prior[:,col],idx)
        mu[:,:,2]=np.minimum(mu[:,:,2],mu[:,:,1])
        mu[:,:,8]=np.minimum(mu[:,:,8],mu[:,:,1]-mu[:,:,2])
        mu[:,:,9]=np.minimum(mu[:,:,9],mu[:,::-1,2])
        return mu
    mu=weight*predict_stats(8,'V2')+(1-weight)*predict_stats(5,'P')
    return {ms[i].panel['key']:(mu[k],d[4][i]) for k,i in enumerate(ids) if idx[k]}


def generate(work):
    guard()
    mod=work/'modelo_europa'
    season=mod/'salida/temporada_2627.json'
    day=load(season)['updated']
    cut=str(date.fromisoformat(day)+timedelta(days=1))
    check(DAY<=day<'2027-07-01','Fuera de la temporada 2026/27')
    u.OUT=work
    datos.SNAP=season
    for module in (datos,nv,nv.p6,sys.modules['observaciones'],sys.modules['nucleo']):
        module.FREEZE=day
    nv.a.CACHE=mod/'datos/openmatchday_2627'
    nv.a.YEAR=2026
    nv.a.TODAY=date.fromisoformat(day)
    check(nv.a is u.actual,'Origen de datos duplicado')
    ms=nv.matches()
    check(all(m.score is None or m.day<cut for m in ms),'Corte de liga')
    intl=load(mod/'internacional/salida/panel.json')
    _,past,_,hs,_,_,full,events=u.inputs((ms,intl))
    stats=statistics(ms,work)
    engine=u.Modelo(ms,2026)
    forecast=closing(ms,past,hs,full,events,cut,engine)
    extras=load(work/'extras.json')
    new={}
    for m in ms:
        if not m.panel:continue
        g=m.panel
        key=g['key']
        extras[key].update({k:g[k] for k in ('liga','fecha','jornada','local','visita')})
        if m.score is not None or m.week<2 or m.day<cut:continue
        values,trace=stats[key]
        row=step9(engine,m,cut,values)
        dates=[d for side in trace for d in (side['ultima'],side['parte'],side['parteNombres']) if d]
        dates.extend([g['movil']['hasta'],max(p.day for p in past if p.league==m.league and p.week<m.week)])
        if events:dates.append(max(e['d'] for e in events))
        check(max(dates)<cut<=m.day,'Entrada futura')
        row.update({k:g[k] for k in ('liga','fecha','jornada','local','visita')})
        row.update(probabilidad=forecast(m),hasta=max(dates),generado_con=day,
                   equipos=[{k:v for k,v in side.items() if k!='ids'} for side in trace])
        check(key not in new and abs(sum(row['probabilidad'])-1)<1e-10 and
              np.isfinite(row['estimacion']).all() and min(row['probabilidad'])>=0,'Panel inválido')
        new[key]=row
    save(work/'panel_nuevo.json',dict(juegos=new,extras=extras,uefa=len(events),corte=cut,
                                       hasta=day,terminados=len(past)))
    print('Paso 14',len(events),len(past),len(new),cut,flush=True)


if __name__=='__main__':
    if sys.argv[1:] == ['--comprobar']:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            print(replay(Path(tmp)))
    else:
        generate(Path(sys.argv[1]).resolve())
