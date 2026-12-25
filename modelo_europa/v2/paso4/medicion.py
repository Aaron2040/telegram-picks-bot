"""Evaluación emparejada por fecha y partido. El modelo ganador ya está fijado."""
from perfiles import np, read, save, table, FINAL, P3, OUT, LEAGUES, frozen
from nucleo import output, poisson
import evaluar as ev

def score_rows(ms,preds):
    mapping={'hibrido':'Híbrido','movil':'Híbrido J2'}
    density={}
    for k in mapping:
        items={i:(ms[i].panel[k],ms[i].score) for i in preds if ms[i].score is not None
               and (ms[i].panel.get(k) or {}).get('probabilidad')}
        density[k]=dict(zip(items,ev.hybrid_density(list(items.values()))))
    rows=[]
    audit=[]
    for i,p in sorted(preds.items()):
        m=ms[i]
        if m.score is None:continue
        record=dict(fecha=m.day,liga=m.league,jornada=m.week,local=m.panel['local'],
                    visita=m.panel['visita'],final='%d-%d'%m.score,corte=p['corte'],codigo=p['codigo'])
        scores={}
        for key,label in {'seleccionada':'V2','completa':'Completa','BXT':'Combinada','B':'Base',**mapping}.items():
            if key in mapping:
                if i not in density[key]:continue
                card=m.panel[key]
                assert card['hasta']<m.day
                mass=density[key][i]
            else:
                card=output(p[key])
                mass=poisson(p[key])[m.score]
            scores[label]=ev.grade(m,card['probabilidad'],card['marcadores'],mass)
            record[label]=' / '.join('%d-%d'%(u['local'],u['visita']) for u in card['marcadores'][:3])
            record['acierto '+label]=int(scores[label][4])
        assert 'Híbrido J2' in scores
        rows.append((i,m,scores))
        audit.append(record)
    fields=dict.fromkeys(k for r in audit for k in r)
    table('por_partido.csv',[{k:r.get(k,'') for k in fields} for r in audit])
    return rows

def compare(rows,reference):
    dates,ids=np.unique([m.day for _,m,s in rows],return_inverse=True)
    n=len(dates)
    mults=np.random.default_rng(ev.SEED).multinomial(n,np.full(n,1/n),size=ev.B)
    sims={}
    stats={}
    values={}
    for name in ('V2',reference,'Completa','Combinada','Base'):
        vals=np.stack([s[name] for _,_,s in rows])
        metrics,reps,bins=ev.estimates(vals,ids,mults)
        stats[name]=dict(aciertos=vals[:,3:6].sum(0).astype(int).tolist(),
            metricas=dict(zip(ev.FIELDS,metrics.tolist())),
            ic=dict(zip(ev.FIELDS,np.quantile(reps,[.025,.975],axis=0).T.tolist())),calibracion=bins)
        values[name]=vals
        sims[name]=reps
    comparisons={}
    for a,b in [('V2',reference),('Completa',reference),('Combinada',reference),('V2','Base'),('Completa','Combinada')]:
        intervals=np.quantile(sims[a]-sims[b],[.025,.975],axis=0).T.tolist()
        differences={k:[stats[a]['metricas'][k]-stats[b]['metricas'][k],*ci] for k,ci in zip(ev.FIELDS,intervals)}
        delta=values[a][:,4]-values[b][:,4]
        comparisons[a+' vs '+b]=dict(ganados=int((delta>0).sum()),perdidos=int((delta<0).sum()),metricas=differences)
    return dict(n=len(rows),dias=n,inicio=str(dates[0]),fin=str(dates[-1]),referencia=reference,
                modelos=stats,diferencias=comparisons)

def report(ms,preds,records,model):
    rows=score_rows(ms,preds)
    by_id=dict(zip(sorted(preds),records))
    assert len(rows)==1320
    slices={'Híbrido habitual':([r for r in rows if 'Híbrido' in r[2]],'Híbrido'),
            'Diciembre':([r for r in rows if r[1].day>=FINAL],'Híbrido J2'),
            'Desde J2':(rows,'Híbrido J2')}
    summary={}
    breakdown=[]
    control=read(P3/'resultados/comparacion.json')
    for label,(subset,ref) in slices.items():
        stat=compare(subset,ref)
        summary[label]=stat
        old=control['Híbrido reciente' if label=='Híbrido habitual' else label]
        for k,prev in [('Base','V2 base'),(ref,ref)]:
            assert stat['n']==old['n']
            assert stat['modelos'][k]['aciertos']==old['modelos'][prev]['aciertos']
        if label!='Desde J2':assert all(preds[i]['codigo']==model['codigo'] for i,_,_ in subset)
        support={}
        for var in ('definicion_xg','definicion_puerta','posesion','portero_partidos'):
            amounts=[min(h[var] for h in by_id[i]['historial']) for i,m,s in subset]
            support[var]=dict(ambos=sum(n>0 for n in amounts),ambos_cinco=sum(n>=5 for n in amounts))
        stat['soporte']=support
        print(label,stat['n'],{k:(v['aciertos'],round(v['metricas']['log_marcador'],5)) for k,v in stat['modelos'].items()})
        print('cambio top3',[(k,np.round(np.array(v['metricas']['top3'])*100,2)) for k,v in stat['diferencias'].items()][:2])
        for league in LEAGUES:
            part=[s for i,m,s in subset if m.league==league]
            if not part:continue
            v=np.stack([r['V2'] for r in part]);h=np.stack([r[ref] for r in part])
            breakdown.append(dict(muestra=label,liga=league,n=len(part),referencia=ref,
                v2_top3=int(v[:,4].sum()),hibrido_top3=int(h[:,4].sum()),
                diferencia_pp=round(100*(v[:,4]-h[:,4]).mean(),3),
                v2_log_loss=float(v[:,0].mean()),hibrido_log_loss=float(h[:,0].mean())))
    save('comparacion.json',summary)
    table('por_liga.csv',breakdown)
    assert frozen()==read(OUT/'integridad.json')
