"""Tablas por fecha, sección y liga. No ajustar tras la selección."""
from .seleccion import *
from .referencia import reference
from functools import lru_cache

@lru_cache(maxsize=5)
def draws(n):
    return np.random.default_rng(2627).multinomial(n,np.full(n,1/n),size=10000).astype(float)

def interval(days,values):
    dates,ids=np.unique(days,return_inverse=True)
    n=len(dates)
    sums=np.zeros((n,values.shape[1]))
    np.add.at(sums,ids,values)
    weights=draws(n)
    dist=(weights@sums)/(weights@np.bincount(ids))[:,None]
    return np.quantile(dist,[.025,.975],axis=0)

def paired(games,first,second,info,counts,cal,stat=None):
    names=list(first)
    a,b=[np.array([v[k] for k in names]).T for v in (first,second)]
    ok=np.isfinite(a).all(1)&np.isfinite(b).all(1)
    leagues=np.array([g['lg'] for g in games])
    days=np.array([g['day'] for g in games])
    result=[]
    passed=False
    for lg in ('TOTAL',*LG):
        mask=ok if lg=='TOTAL' else ok&(leagues==lg)
        n=int(mask.sum())
        if not n:continue
        x,y=a[mask],b[mask]
        cols=len(names)
        vals=np.column_stack((x,y,x-y))
        lo,hi=interval(days[mask],vals)
        means=vals.mean(0)
        meta=dict(**info,liga=lg,partidos=n,fechas=len(set(days[mask])),observaciones=n*(2 if stat else 1))
        for j,k in enumerate(names):
            hit=k in ('acierto','top3')
            result.append(dict(**meta,metrica=k,valor=means[j],ic_inf=lo[j],ic_sup=hi[j],
                               valor_ref=means[j+cols],ref_inf=lo[j+cols],ref_sup=hi[j+cols],
                               diferencia=means[j+cols*2],delta_inf=lo[j+cols*2],delta_sup=hi[j+cols*2],
                               aciertos=round(means[j]*meta['observaciones']) if hit else '',
                               aciertos_ref=round(means[j+cols]*meta['observaciones']) if hit else ''))
        if lg=='TOTAL':
            passed=bool(hi[2*cols]<0 and all(x[:,j].sum()>=y[:,j].sum() for j,k in enumerate(names) if k in ('acierto','top3')))
        if stat:
            for label,arr in zip(['variante','referencia'],stat[:2]):
                p=arr[mask].ravel()
                real=stat[2][mask].ravel()
                for k in np.unique(p//5):
                    subset=(p//5==k)
                    cal.append(dict(**info,liga=lg,serie=label,desde=int(5*k),hasta_excluido=int(5*k+5),
                                    equipos=int(subset.sum()),media=p[subset].mean(),observado=real[subset].mean(),
                                    sesgo=(p[subset]-real[subset]).mean()))
    return result,passed

def run_stage(year):
    stamp=HERE/f'cierre_{year}.json'
    ensure(not stamp.exists(),'Corte ya evaluado')
    if year>2024:ensure((HERE/f'cierre_{year-1}.json').exists(),'Falta el cierre previo')
    specs=read(HERE/'eleccion.json')
    jobs=[]
    for k,v in specs.items():
        for tag,s in v['variants'].items():
            if year==2024 or tag==v['winner'] or (year==2025 and tag=='A'):
                jobs.append((SECTIONS[k],s))
    fit(year,jobs)
    test=cohort(universe(year),year)
    y=arrays(test)
    if year==2026:
        usable=np.array([g['w']>=2 for g in test])
        p,top,mu,err=reference([g for g,z in zip(test,usable) if z])
        ensure(err.max()<1e-7,'Imposible reproducir masa del marcador de V2')
        groups={'1320':np.array([g['day']<='2026-12-22' for g in test])&usable,
                'sellados':np.array([g['day']>'2026-12-22' for g in test])&usable}
    else:groups={str(year):np.ones(len(test),bool)}
    rows,cal,sources=[],[],[]
    result={}
    for k,entry in specs.items():
        f=SECTIONS[k]
        options=entry['variants']
        tags=list(options) if year==2024 else [entry['winner']]
        for tag in tags:
            x,count=forecast(year,test,f,options[tag])
            sources.append(dict(seccion=k,variante=tag,receta=name(f,options[tag]),ejemplos=count['n'],
                **{z:count.get(z,0) for z in ['L_prev','U_prev','C_prev','D_prev','L_curso','U_curso','C_curso']}))
            if year!=2026:
                base=forecast(year,test,f,options['A'])[0]
            for cut,mask in groups.items():
                stat=k in F
                if year==2026:
                    ix=mask[usable]
                    base=mu[ix,:,F.index(k) if stat else 0]
                    ref=measures(k,y[mask],base,p[ix],top[ix])
                else:ref=measures(k,y[mask],base)
                variant=measures(k,y[mask],x[mask])
                info=dict(corte=cut,seccion=k,variante=tag,referencia='V2' if year==2026 else 'A')
                part,ok=paired([g for g,z in zip(test,mask) if z],variant,ref,info,count,cal,
                               (x[mask],base,y[mask,:,F.index(k)]) if stat else None)
                ensure(len(part)>0,'Sin casos')
                rows.extend(part)
                if year==2025:
                    result[k]=dict(elegida=tag,pasa=ok,motivo='se mantiene A' if tag=='A' else
                                  ('supera criterio' if ok else 'sin evidencia suficiente o menos aciertos'))
    artifacts=[]
    for lab,table in [('metricas',rows),('calibracion',cal),('fuentes',sources)]:
        path=HERE/f'{lab}_{year}.csv'
        dump(path,table)
        artifacts.append(path)
    save(stamp,dict(eleccion=digest(HERE/'eleccion.json'),protocolo=digest(HERE/'PROTOCOLO.md'),
         ficheros={p.name:digest(p) for p in artifacts},decision=result))
    for z in rows:
        if z['liga']=='TOTAL' and z['metrica'] in ('rps','mae','ll_marcador'):
            print(z['corte'],z['seccion'],z['variante'],z['partidos'],
                  *(round(z[q],6) for q in ['valor','valor_ref','delta_inf','delta_sup']))
    if year==2025:print('Pasan',[k for k,v in result.items() if v['pasa']])

if __name__=='__main__':run_stage(int(sys.argv[1]))
