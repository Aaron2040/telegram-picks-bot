"""Puntuación de una única emisión local. Sin ajustes."""
from .modelo import *
from ..x13.evaluar import draws

def scores(x,y):
    return np.stack([abs(x-y).mean(1),(np.floor(x+.5)==y).mean(1),(x-y).mean(1)],axis=1)

def paired(days,x,b,y):
    dates,ix=np.unique(days,return_inverse=True)
    a,base=scores(x,y),scores(b,y)
    sums=np.zeros((len(dates),3))
    np.add.at(sums,ix,a-base)
    w=draws(len(dates))
    d=(w@sums)/(w@np.bincount(ix))[:,None]
    lo,hi,adjlo,adjhi=np.quantile(d,[.025,.975,.025/3,1-.025/3],axis=0)
    rows=[]
    for i,label in enumerate(['mae','acierto','sesgo']):
        rows.append(dict(metrica=label,x14=a[:,i].mean(),ref=base[:,i].mean(),delta=(a-base)[:,i].mean(),
            inf=lo[i],sup=hi[i],bonf_inf=adjlo[i],bonf_sup=adjhi[i],
            aciertos_x14=round(y.size*a[:,i].mean()) if i==1 else '',
            aciertos_ref=round(y.size*base[:,i].mean()) if i==1 else ''))
    return rows

def evaluate():
    cfg=read(HERE/'congelado.json')
    path=PR/'prueba.npz'
    ensure(not (HERE/'cierre.json').exists() and digest(path)==cfg['sha256'],'Prueba cerrada o archivo diferente')
    for name,sha in cfg['fuentes'].items():ensure(digest(HERE/name)==sha,'Cambió el código')
    rows=[]
    with np.load(path,allow_pickle=False) as v:
        for year in ['25','26']:
            day=v['dias'+year]
            league=v['ligas'+year]
            for targets in [MAIN,*[(j,) for j in TARGETS]]:
                field='conjunto' if len(targets)>1 else F[targets[0]]
                def subset(m):return v[m][:,:,list(targets)].reshape(len(day),-1)
                y=subset('real'+year)
                if year=='25':
                    def old(tag):return np.stack([v[tag+'_'+F[j]] for j in targets],axis=2).reshape(len(day),-1)
                    x=old('x14')
                    refs={'X13 LC':old('lc')}
                else:
                    x=subset('x14')
                    refs={'V2':subset('v2'),'X13-C1':subset('x13')}
                    if targets[0] in SECOND:np.testing.assert_array_equal(refs['V2'],refs['X13-C1'])
                ok=np.isfinite(y).all(1)&(y>=0).all(1)&(y==np.floor(y)).all(1)
                for arr in [x,*refs.values()]:ok &=np.isfinite(arr).all(1)
                batches={'global':ok}
                if year=='26':
                    batches.update(reconstruido=ok&~v['emitidos'],sellado=ok&v['emitidos'])
                for batch,eligible in batches.items():
                    if not eligible.any():continue
                    for code in ['TOTAL',*LG]:
                        use=eligible if code=='TOTAL' else eligible&(league==code)
                        if not use.any():continue
                        n,nd=int(use.sum()),len(set(day[use]))
                        for ref,b in refs.items():
                            metrics=paired(day[use],x[use],b[use],y[use])
                            meta=dict(corte=year,grupo=batch,liga=code,objetivo=field,referencia=ref,partidos=n,
                                casos=y[use].size,fechas=nd)
                            for metric in metrics:rows.append(dict(**meta,**metric))
                            if code=='TOTAL' and batch=='global':
                                print(year,field,ref,n,nd,*(round(metrics[0][f],5) for f in ('ref','x14','inf','sup')),
                                      metrics[1]['aciertos_ref'],metrics[1]['aciertos_x14'])
    dump(HERE/'resultados.csv',rows)
    dump(HERE/'resumen.csv',[m for m in rows if m['liga']=='TOTAL' and m['grupo']=='global'])
    save(HERE/'cierre.json',dict(utc=r.iso(r.now()),ficheros={p.name:digest(p) for p in HERE.iterdir()
              if p.suffix in {'.csv','.json'} or p.name=='medir.py'}))
if __name__=='__main__':evaluate()
