"""Medición única de las cantidades pronosticadas por X14.1."""
from .modelo import *
from ..x14.medir import paired
from ..x14.modelo import SECOND
def evaluate():
    cfg=read(HERE/'congelado.json')
    ensure(not (HERE/'cierre.json').exists(),'Cierre ya registrado')
    ensure(digest(PR/'emision.npz')==cfg['sha256'] and digest(ORIGINAL/'prueba.npz')==cfg['origen'],'Cambio de matriz')
    for name,sha in cfg['huellas'].items():
        ensure(digest((HERE if (HERE/name).exists() else PR)/name)==sha,'Cambió '+name)
    rows=[]
    with np.load(ORIGINAL/'prueba.npz',allow_pickle=False) as v,np.load(PR/'emision.npz',allow_pickle=False) as exp:
        for year in ['25','26']:
            day=v['dias'+year]
            league=v['ligas'+year]
            for targets in [MAIN,*[(j,) for j in TARGETS]]:
                field='conjunto' if len(targets)>1 else F[targets[0]]
                def subset(m):return m[:,:,list(targets)].reshape(len(day),-1)
                y=subset(v['real'+year])
                if year=='25':
                    def hist(a,tag):return np.stack([a[tag+'_'+F[j]] for j in targets],axis=2).reshape(len(day),-1)
                    x=hist(exp,'x141')
                    refs={'X13 LC':hist(v,'lc'),'X14':hist(v,'x14')}
                else:
                    x=subset(exp['x141'])
                    refs={'V2':subset(v['v2']),'X13-C1':subset(v['x13']),'X14':subset(v['x14'])}
                    if targets[0] in SECOND:np.testing.assert_array_equal(refs['V2'],refs['X13-C1'])
                ok=np.isfinite(y).all(1)&(y>=0).all(1)&(y==np.floor(y)).all(1)
                for arr in [x,*refs.values()]:ensure(np.isfinite(arr[ok]).all(),'Partidos incompletos')
                for code in ['TOTAL',*LG]:
                    use=ok if code=='TOTAL' else ok&(league==code)
                    if not use.any():continue
                    n,nd=int(use.sum()),len(set(day[use]))
                    for ref,b in refs.items():
                        metrics=paired(day[use],x[use],b[use],y[use])
                        meta=dict(corte=year,liga=code,objetivo=field,referencia=ref,partidos=n,casos=y[use].size,fechas=nd)
                        for metric in metrics:
                            rows.append(dict(**meta,**{k.replace('x14','x141'):v0 for k,v0 in metric.items()}))
                        if code=='TOTAL':
                            print(year,field,ref,n,*(round(metrics[0][f],6) for f in ('ref','x14','inf','sup')),
                                  metrics[1]['aciertos_ref'],metrics[1]['aciertos_x14'])
    dump(HERE/'resultados.csv',rows)
    dump(HERE/'resumen.csv',[m for m in rows if m['liga']=='TOTAL'])
    save(HERE/'cierre.json',dict(utc=r.iso(r.now()),ficheros={p.name:digest(p) for p in HERE.iterdir()
              if p.suffix in {'.csv','.json'} or p.name=='medir.py'}))
if __name__=='__main__':evaluate()
