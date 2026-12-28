"""Comparaciones pareadas en la única prueba de 2025/26."""
from .entrenar import *
from ..evaluar import draws

def compare(metric,reference,days):
    columns=list(metric)
    a,b=[np.stack([v[c] for c in columns],axis=1) for v in (metric,reference)]
    ensure(np.isfinite(a).all() and np.isfinite(b).all(),'Casos incompletos')
    dates,ids=np.unique(days,return_inverse=True)
    sums=np.zeros((len(dates),len(columns)))
    np.add.at(sums,ids,a-b)
    w=draws(len(dates))
    delta=(w@sums)/(w@np.bincount(ids))[:,None]
    q=np.quantile(delta,[.0025,.025,.975,.9975],axis=0)
    return [dict(metrica=k,candidato=a[:,i].mean(),base=b[:,i].mean(),delta=(a[:,i]-b[:,i]).mean(),
             inferior=q[1,i],superior=q[2,i],inf_ajustado=q[0,i],sup_ajustado=q[3,i]) for i,k in enumerate(columns)]

def evaluate():
    final=HERE/'cierre.json'
    ensure(not final.exists(),'Prueba cerrada')
    games=ax.cohort(read(A/'union.json'),YEAR)
    labels=mo.arrays(games)
    days=np.array([g['day'] for g in games])
    leagues=np.array([g['lg'] for g in games])
    snapshot=A/'predicciones.npz'
    outcomes=[]
    decisions=[]
    with np.load(snapshot,allow_pickle=False) as pred:
        for j in [*J,0]:
            target=F[j] if j else 'X8B_1X2'
            options=['R','L','LC'] if j else ['R','L']
            models={k:pred[target+'_'+k] for k in options}
            ok=np.isfinite(labels[:,:,j]).all(1)
            for a in models.values():ok &=np.isfinite(a).all(1)
            for lg in ('TOTAL',*LG):
                mask=ok if lg=='TOTAL' else ok&(leagues==lg)
                if not mask.any():continue
                scores={k:val.measures(target,labels[mask],a[mask]) for k,a in models.items()}
                for trial,base in ([('LC','R'),('L','R'),('LC','L')] if j else [('L','R')]):
                    rows=compare(scores[trial],scores[base],days[mask])
                    meta=dict(objetivo=target,liga=lg,modelo=trial,referencia=base,partidos=int(mask.sum()),
                              fechas=len(set(days[mask])),casos=int(mask.sum())*(2 if j else 1))
                    for row in rows:
                        hits=row['metrica']=='acierto'
                        outcomes.append(dict(**meta,**row,
                            aciertos=round(row['candidato']*meta['casos']) if hits else '',
                            aciertos_ref=round(row['base']*meta['casos']) if hits else ''))
                    if lg=='TOTAL':
                        loss=rows[0]
                        hit=next(v for v in rows if v['metrica']=='acierto')
                        d=dict(**meta,**loss,aciertos=round(hit['candidato']*meta['casos']),
                            aciertos_ref=round(hit['base']*meta['casos']))
                        d.update(favorable=loss['superior']<0 and d['aciertos']>=d['aciertos_ref'],
                                 robusto=loss['sup_ajustado']<0 and d['aciertos']>=d['aciertos_ref'])
                        decisions.append(d)
                        print(target,trial,base,d['partidos'],*[round(loss[k],5) for k in ('base','candidato','inferior','superior')],
                              d['aciertos_ref'],d['aciertos'],d['favorable'],d['robusto'])
    dump(HERE/'resultados.csv',outcomes)
    dump(HERE/'resumen.csv',decisions)
    save(final,dict(prueba=YEAR,semilla=2627,remuestreos=10000,predicciones=digest(snapshot),
           archivos={p.name:digest(p) for p in HERE.iterdir() if p.suffix in {'.csv','.py'} or p.name=='PROTOCOLO.md'}))

if __name__=='__main__':evaluate()
