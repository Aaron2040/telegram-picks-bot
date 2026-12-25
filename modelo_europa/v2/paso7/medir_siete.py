"""Medir los aciertos por equipo, los totales y el marcador en las mismas fechas."""
from novedades import *
H='Híbrido'
J='Híbrido J2'

def count_metrics(actual,pred):
    # Las primeras diez columnas son valores por equipo, las últimas diez, totales.
    round_count=lambda z:np.floor(z+.5)
    hits=(actual==round_count(pred)).mean(1)
    mae=abs(actual-pred).mean(1)
    total=actual.sum(1)
    thit=total==round_count(pred.sum(1))
    terr=abs(total-pred.sum(1))
    return np.column_stack((hits,mae,thit,terr))

def intervals(vals,ids,mults):
    grouped=np.zeros((mults.shape[1],vals.shape[1]+1))
    np.add.at(grouped,ids,np.column_stack((vals,np.ones(len(ids)))))
    samples=mults@grouped
    return samples[:,:-1]/samples[:,[-1]]

def score_all(ms):
    pool={(m.league,m.day,m.panel['local'],m.panel['visita']):m for m in ms if m.panel and m.week>=2}
    rows=read(OUT/'previsiones_auditoria.json')
    picked='V2'
    published=[]
    details=[]
    stats=[]
    exported=[]
    for r in rows:
        m=pool.pop((r['liga'],r['fecha'],r['local'],r['visita']))
        assert r['corte']<=m.day
        sel=output(np.array(r[picked]['estimacion'])[:,0])
        exported.append({**{k:r[k] for k in ('liga','fecha','jornada','local','visita','corte','historial')},
                         **sel,**r[picked], 'codigo':picked})
        if m.score is not None:published.append((m,r))
    assert not pool and len(published)==1320
    write('pronosticos.json',exported)
    keys={'movil':J,'hibrido':H}
    mass={}
    for key in keys:
        selected={m.key:(m.panel[key],m.score) for m,_ in published if (m.panel.get(key) or {}).get('probabilidad')}
        mass[key]=dict(zip(selected,ev.hybrid_density(list(selected.values()))))
    games=[]
    for m,r in published:
        estimates={}
        grades={}
        obs=m.panel['real']
        shared={k:r[k] for k in ('fecha','liga','local','visita','jornada')}
        detail=dict(**shared,final='%d-%d'%m.score)
        for code in [*LABELS,*keys]:
            if code in keys:
                if m.key not in mass[code]:continue
                c=m.panel[code];ref=keys[code]
                assert c['hasta']<m.day
                prob=mass[code][m.key]
                estimates[ref]=c['medias']
            else:
                ref=code
                mu=np.asarray(r[code]['estimacion'])[:,0]
                c=output(mu)
                prob=poisson(mu)[m.score]
                estimates[ref]=r[code]['estimacion']
            grades[ref]=ev.grade(m,c['probabilidad'],c['marcadores'],prob)
            detail[ref]=' / '.join('%d-%d'%(s['local'],s['visita']) for s in c['marcadores'][:3])
            detail['acierto '+ref]=int(grades[ref][4])
        assert J in estimates
        details.append(detail)
        for i in (0,1):
            for k,stat in enumerate(MARKETS):
                stats.append(dict(**shared,equipo=m.panel['local' if not i else 'visita'],estadistica=stat,
                    observado=obs[i][k],**{key:round(arr[i][k],7) for key,arr in estimates.items()}))
        games.append((m,grades,estimates))
    table('partidos.csv',details)
    table('estadisticas_por_equipo.csv',stats)
    return games

def evaluate(games,ref):
    day,ids=np.unique([m.day for m,_,_ in games],return_inverse=True)
    n=len(day)
    mults=np.random.default_rng(ev.SEED).multinomial(n,np.full(n,1/n),size=ev.B)
    results={}
    scored={}
    count={}
    raw={}
    bins={}
    y=np.array([m.panel['real'] for m,_,_ in games])
    for k in [ref,*LABELS]:
        vals=np.stack([g[k] for _,g,_ in games])
        raw[k]=vals
        scores,samples,b=ev.estimates(vals,ids,mults)
        scored[k]=samples
        predictions=np.array([est[k] for _,_,est in games])
        assert predictions.shape==y.shape and np.isfinite(predictions).all()
        metrics=count_metrics(y,predictions)
        count[k]=metrics
        bins[k]=intervals(metrics,ids,mults)
        stats=metrics.mean(0)
        results[k]=dict(aciertos=vals[:,3:6].sum(0).astype(int).tolist(),
             metricas=dict(zip(ev.FIELDS,scores.tolist())),
             intervalos=dict(zip(ev.FIELDS,np.quantile(samples,[.025,.975],axis=0).T.tolist())),
             calibracion=b,por_equipo={name:dict(exactos=int(metrics[:,ix].sum()*2),
                 acierto=float(stats[ix]),mae=float(stats[10+ix]),total_exacto=int(metrics[:,20+ix].sum()),
                 acierto_total=float(stats[20+ix]),mae_total=float(stats[30+ix])) for ix,name in enumerate(MARKETS)})
    diffs={}
    for k in LABELS:
        for base in (ref,'P','XI'):
            if base==k:continue
            # Las parejas se conservan en las fechas remuestreadas, incluyendo los dos equipos.
            ci=np.quantile(scored[k]-scored[base],[.025,.975],axis=0).T.tolist()
            ch={m:[results[k]['metricas'][m]-results[base]['metricas'][m],*ends]
                for m,ends in zip(ev.FIELDS,ci)}
            sm=(count[k]-count[base]).mean(0)
            bounds=np.quantile(bins[k]-bins[base],[.025,.975],axis=0).T.tolist()
            stat={name:{m:[float(sm[ix+j]),*bounds[ix+j]] for j,m in
                  [(0,'acierto'),(10,'mae'),(20,'acierto_total'),(30,'mae_total')]} for ix,name in enumerate(MARKETS)}
            change=raw[k][:,4]-raw[base][:,4]
            diffs[k+' vs '+base]=dict(cambio=ch,equipos=stat,ganados=int((change>0).sum()),perdidos=int((change<0).sum()))
    return dict(n=len(games),inicio=str(day[0]),fin=str(day[-1]),dias=n,referencia=ref,
                modelos=results,diferencias=diffs)

def evaluate_six(ms):
    games=score_all(ms)
    slices={'Híbrido habitual':([g for g in games if H in g[1]],H),
            'Diciembre':([g for g in games if g[0].day>=FINAL],J),
            'Desde J2':(games,J)}
    old=read(P4/'resultados/comparacion.json')
    prev=read(P5/'resultados/comparacion.json')
    results={};league=[];comparison=[]
    for label,(subset,ref) in slices.items():
        data=evaluate(subset,ref)
        results[label]=data
        baseline=prev[label]['modelos']['P']
        assert baseline['aciertos']==data['modelos']['P']['aciertos']
        assert old[label]['modelos'][ref]['aciertos']==data['modelos'][ref]['aciertos']
        print(label, data['n'],flush=True)
        for k,v in data['modelos'].items():
            print(k,v['aciertos'],round(v['metricas']['log_marcador'],6),
                '' if k==ref else np.round(np.array(data['diferencias'][k+' vs '+ref]['cambio']['top3'])*100,2))
            for name,me in v['por_equipo'].items():
                comparison.append(dict(muestra=label,n=len(subset),modelo=LABELS.get(k,k),
                    estadistica=name,**me))
            for l in LEAGUES:
                part=[grades[k] for m,grades,_ in subset if m.league==l]
                if part:
                    z=np.array(part)
                    league.append(dict(muestra=label,liga=l,n=len(part),modelo=LABELS.get(k,k),
                        aciertos_top3=int(z[:,4].sum()),**dict(zip(ev.FIELDS[:-1],z.mean(0)[:-1]))))
    write('comparacion.json',results)
    table('resumen_estadisticas.csv',comparison)
    table('por_liga.csv',league)
    report(results,ms)


def report(results,ms):
    matches_by_key={(m.league,m.day,m.panel['local'],m.panel['visita']):m for m in ms if m.panel and m.week>=2}
    cards=read(OUT/'pronosticos.json')
    identifiers={}
    counts=Counter()
    for row in cards:
        m=matches_by_key[row['liga'],row['fecha'],row['local'],row['visita']]
        dates=[d['parte'] for d in row['historial'] if d['parte']]
        if m.score:
            counts['bajas_ambos']+=int(len(dates)==2)
            counts['bajas_alguno']+=int(bool(dates))
            for side,g in enumerate(row['historial']):
                if len(g['ids'])!=11:continue
                counts['equipos']+=1
                counts['aciertos']+=len(set(g['ids'])&m.starters[side])
        else:counts['partes_proximos']+=len(dates)
        trace=[{k:v for k,v in z.items() if k!='ids'} for z in row['historial']]
        identifiers[m.panel['key']]=dict(**{k:row[k] for k in ('fecha','liga','jornada','local','visita','estimacion','marcadores','probabilidad','corte')},
                equipos=trace,hasta=max((d for g in trace for d in [g['ultima'],g['parte'],g['parteNombres']] if d),default=None),
                generado_con=FREEZE)
    summary={}
    for key,r in results.items():
        h=r['referencia']
        summary[key]=dict(n=r['n'],ref=h,modelos={t:r['modelos'][t]['aciertos'] for t in (h,'V2')},
                          inicio=r['inicio'],fin=r['fin'],
                          estadisticas={t:r['modelos'][t]['por_equipo'] for t in (h,'V2')},
                          diferencia=r['diferencias']['V2 vs '+h]['cambio']['top3'])
    assert len(identifiers)==1440
    write('panel_previo.json',dict(temporada=read(SNAP)['season'],hasta=FREEZE,juegos=identifiers,
                            comparacion=summary,cobertura=counts,extras=read(OUT/'extras.json')))
    print('Cobertura',counts)
if __name__=='__main__':evaluate_six(matches())
