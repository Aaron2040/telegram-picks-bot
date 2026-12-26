"""Generar la entrega de X5.1. Nunca se escribe en el registro de producción."""
import csv
import json
import numpy as np
from . import entradas as src, motor as m

HERE = src.HERE
PRIVATE = HERE/'privado'


def write(name,header,body):
    with (HERE/name).open('w',encoding='utf-8-sig',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(header)
        out.writerows(body)


def tables(a,results,market):
    ref,full,control = results
    rows,leagues = [],[]
    for label,new in [('X5',full),('Control progresivo',control)]:
        for sample,ix in [('M1',market),('Total',np.ones(len(market),bool)),('Respaldo',~market)]:
            for k,x in ref.items():
                if label!='X5' and k not in m.FIELDS and not k.startswith('MAE ') and k!='Nueve estadísticas':
                    continue
                result = m.summary(x[ix],new[k][ix],a['d'][ix])
                if result is None:
                    continue
                mult = 2 if k in m.FIELDS else 18 if k=='Nueve estadísticas' else int(k in ('1X2','Top 1','Top 3','Top 5'))
                den = result[0]*mult
                counts = [den,*[round(t*den) for t in result[2:4]]] if den else ['','','']
                rows.append([label,sample,k,*result,*counts])
        if label=='X5':
            for league in sorted(set(a['lg'])):
                ix = a['lg']==league
                for k,x in ref.items():
                    ok = ix & np.isfinite(x+new[k])
                    if ok.any():
                        leagues.append([league,k,ok.sum(),(ok&market).sum(),x[ok].mean(),new[k][ok].mean()])
    write('comparacion.csv',['versión','muestra','métrica','partidos','fechas','V2','X5','delta',
                             'IC025','IC975','denominador','aciertos V2','aciertos X5'],rows)
    write('ligas.csv',['liga','métrica','n','con M1','V2','X5'],leagues)


def run():
    a,games = src.current()
    ix,mat,res = src.market(games)
    pool = src.candidates(a,games)
    fixed,rolling,last = m.routes(a,pool)
    names = np.array(list(pool))
    s,routes = m.combine(pool,names[fixed])
    ctrl,progressive = m.combine(pool,names[rolling])
    base,grid = m.assemble(a,ix,mat)
    market = np.zeros(len(base),bool)
    market[ix] = True
    y = a['y']
    ref = m.metrics(y,a['p'],base,a['s'])
    new = m.metrics(y,a['r4'],grid,s)
    control = m.metrics(y,a['r4'],grid,ctrl)
    for idx,values,keys,counts in [
            (slice(None),ref,('1X2','Top 1','Top 3'),[727,125,370]),
            (ix,ref,('1X2','Top 1','Top 3'),[674,117,342]),
            (ix,new,('Top 1','Top 3'),[125,366]),
            (slice(None),new,('1X2',),[728])]:
        np.testing.assert_equal([values[k][idx].sum() for k in keys],counts)
    src.check((last<a['d']).all(),'Corte inválido')
    active = sorted(set(names[fixed])|{'V2'})
    compact = {k:pool[k] for k in active}
    np.testing.assert_equal(m.combine(compact,names[fixed])[0],s)
    config = dict(version='X5.1',estado='estudio',activo='V2',paralelo=['R1'],
                  signo='R4',marcadores=['M1','X41-E','V2'],rho=-.07,
                  cantidades=dict(zip(m.FIELDS,names[fixed].tolist())),respaldo='V2',
                  fuentes_cantidades=active,archivadas_para_cantidades=sorted(set(pool)-set(active)))
    PRIVATE.mkdir(exist_ok=True)
    # Paquete mínimo por objetivo para reproducir la salida sin cargar el catálogo completo.
    np.savez_compressed(PRIVATE/'compacto.npz',ids=a['id'],probabilidad=a['r4'],
                        marcadores=m.leading(grid),estimacion=s,origen=routes,mercado=market)
    np.savez_compressed(PRIVATE/'control.npz',ids=a['id'],estimacion=ctrl,
                        rutas=progressive,cortes=last,residuo=res,indices=ix)
    (HERE/'catalogo.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    tables(a,(ref,new,control),market)
    usage = []
    for j,label in enumerate(m.FIELDS):
        for k in names:
            n = int((routes[:,j]==k).sum())
            p = int((progressive[:,j]==k).sum())
            if n+p:
                usage.append([label,k,n,p])
    write('uso.csv',['objetivo','especialista','X5','control'],usage)
    print('Partidos',len(base),'M1',len(ix),'fuentes de cantidades',len(pool),'seleccionadas',len(active))


if __name__=='__main__':
    run()
