"""Comparación por pares, con las mismas fechas de remuestreo para todos los modelos."""
from entrenar_bloques import *
import evaluar as ev
from nucleo import poisson
import csv

J2='Híbrido J2'
STANDARD='Híbrido'
B=10000

def save_csv(filename,rows):
    with (OUT/filename).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader()
        w.writerows(rows)

def score_games(ms):
    pool={(m.league,m.day,m.panel['local'],m.panel['visita']):m for m in ms
          if m.panel and m.score is not None and m.week>=2}
    assert len(pool)==1320
    loaded=read(OUT/'pronosticos.json')
    pairs=[]
    for g in loaded:
        k=tuple(g[t] for t in ('liga','fecha','local','visita'))
        if k in pool:pairs.append((pool.pop(k),g))
    assert not pool
    hybrids={'movil':J2,'hibrido':STANDARD}
    density={}
    for key in hybrids:
        selection={m.key:(m.panel[key],m.score) for m,g in pairs if (m.panel.get(key) or {}).get('probabilidad')}
        density[key]=dict(zip(selection,ev.hybrid_density(list(selection.values()))))
    rows=[]
    detail=[]
    for m,g in pairs:
        grades={}
        record=dict(fecha=m.day,liga=m.league,jornada=m.week,local=g['local'],visita=g['visita'],historial_reciente=int(recent(g)),
                    final='%d-%d'%m.score)
        for key,label in {**LABELS,**hybrids}.items():
            if key in hybrids:
                if m.key not in density[key]:continue
                h=m.panel[key]
                assert h['hasta']<m.day
                p=density[key][m.key]
            else:
                h=g[key]
                assert h['entrenado_antes_de']<=m.day
                p=poisson(np.array(h['estimacion'])[:,0])[m.score]
            grades[label]=ev.grade(m,h['probabilidad'],h['marcadores'],p)
            record[label]=' / '.join(str(o['local'])+'-'+str(o['visita']) for o in h['marcadores'][:3])
            record['acierto '+label]=int(grades[label][4])
        assert J2 in grades
        for k in SIGNALS:
            for side,obs in zip(('local','visita'),g[k]['historial']):
                record[k+' previos '+side]=obs['partidos']
                record[k+' fecha '+side]=obs['ultima_disponibilidad']
        rows.append((m,g,grades))
        detail.append(record)
    columns=dict.fromkeys([*detail[0],STANDARD,'acierto '+STANDARD])
    save_csv('por_partido.csv',[{k:r.get(k,'') for k in columns} for r in detail])
    return rows

def compare(rows,reference):
    models=[*LABELS.values(),reference]
    days,ids=np.unique([m.day for m,g,grades in rows],return_inverse=True)
    n=len(days)
    rng=np.random.default_rng(ev.SEED)
    mults=rng.multinomial(n,np.full(n,1/n),size=B)
    bymodel={}
    diffs=[]
    sim={}
    arrays={}
    for model in models:
        vals=np.stack([scores[model] for _,_,scores in rows])
        arrays[model]=vals
        scores,samples,bins=ev.estimates(vals,ids,mults)
        sim[model]=samples
        bymodel[model]=dict(metricas=dict(zip(ev.FIELDS,scores.tolist())),calibracion=bins,
                          aciertos=vals[:,3:6].sum(axis=0).astype(int).tolist(),
                          intervalos=dict(zip(ev.FIELDS,np.quantile(samples,[.025,.975],axis=0).T.tolist())))
    for a1 in LABELS.values():
        for b1 in (reference,LABELS['base']):
            if a1==b1:continue
            ci=np.quantile(sim[a1]-sim[b1],[.025,.975],axis=0).T.tolist()
            net=arrays[a1][:,4]-arrays[b1][:,4]
            change={k:[bymodel[a1]['metricas'][k]-bymodel[b1]['metricas'][k],*limits] for k,limits in zip(ev.FIELDS,ci)}
            diffs.append(dict(modelo=a1,contra=b1,ganados=int((net>0).sum()),perdidos=int((net<0).sum()),cambio=change))
    support={}
    for s in SIGNALS:
        counts=[min(a['partidos'] for a in g[s]['historial']) for _,g,_ in rows]
        support[s]=dict(ambos=sum(c>0 for c in counts),ambos_cinco=sum(c>=5 for c in counts))
    return dict(n=len(rows),dias=n,inicio=str(days[0]),fin=str(days[-1]),referencia=reference,
                cobertura=support,modelos=bymodel,diferencias=diffs)

def recent(g):
    # Diagnóstico de cobertura, sin cambiar los coeficientes ni elegir variantes.
    day=date.fromisoformat(g['fecha'])
    return all(h['partidos']>=5 and h['ultimo_partido'] and
               0<(day-date.fromisoformat(h['ultimo_partido'])).days<=45
               for k in SIGNALS for h in g[k]['historial'])

def run():
    ms=matches()
    rows=score_games(ms)
    last=[r for r in rows if r[0].day>=FINAL]
    short=[r for r in rows if STANDARD in r[2]]
    scopes={'Diciembre':(last,J2),'Desde J2':(rows,J2),'Híbrido reciente':(short,STANDARD)}
    for title,(sub,ref) in list(scopes.items()):
        scopes[title+' con historial reciente']=([r for r in sub if recent(r[1])],ref)
    results={}
    leagues=[]
    control=read(P2/'resultados/evaluacion.json')
    for label,(subset,reference) in scopes.items():
        r=compare(subset,reference)
        results[label]=r
        if label in control:assert r['n']==control[label]['n']
        for key,prev in ([(LABELS['base'],'V2'),(reference,reference)] if label in control else []):
            old=control[label]['modelos'][prev]
            assert old['aciertos']==r['modelos'][key]['aciertos']
            for field in ev.FIELDS:
                assert abs(old['metricas'][field]-r['modelos'][key]['metricas'][field])<1e-10
        print(label,r['n'],r['cobertura'])
        for name,row in r['modelos'].items():
            print(name,row['aciertos'],round(row['metricas']['log_marcador'],6))
        for d in r['diferencias']:
            print(d['modelo'],d['contra'],d['ganados'],d['perdidos'],np.round(np.array(d['cambio']['top3'])*100,3))
        for league in LEAGUES:
            part=[s for m,g,s in subset if m.league==league]
            if not part:continue
            for name in r['modelos']:
                vals=np.stack([s[name] for s in part])
                leagues.append(dict(muestra=label,liga=league,n=len(part),modelo=name,
                    aciertos_top3=int(vals[:,4].sum()),**dict(zip(ev.FIELDS[:-1],vals.mean(axis=0)[:-1]))))
    write('comparacion.json',results)
    save_csv('por_liga.csv',leagues)
    save_csv('cobertura.csv',read(OUT/'datos.json')['cobertura'])
    assert integrity()==read(OUT/'integridad.json')

if __name__=='__main__':run()
