"""Tablas agregadas del desarrollo congelado. No modifica coeficientes."""
import csv
from .congelar import verify
from .entrenar import FROZEN, DEFAULT, MODELS, cov, glm, json, np, replay


def report(dest=DEFAULT):
    verify()
    rows,meta = cov.audit()
    data = json.loads((FROZEN/'ajuste.json').read_bytes())
    packs = {n:json.loads((FROZEN/(n+'.json')).read_bytes()) for n in MODELS}
    lines=[]
    for task,ref in data.items():
        k = 'goles' if task in ('signo','marcador') else task
        matches = [g for g in rows if g['y']==2024 and g['lg'] in meta['rutas'][k]['nucleo']
                   and k in g['actual']]
        obs = np.asarray([g['actual'][k] for g in matches])
        with_cup = np.array([any(g['carga']) for g in matches])
        full = np.ones(len(matches),dtype=bool)
        mask = replay(packs['X1b'],task,matches)[1]
        sets = {'total':full,'con_bloque':mask,'respaldo':~mask,
                'bloque_y_carga':mask & with_cup,'bloque_sin_carga':mask & ~with_cup}
        sets.update({lg:np.array([g['lg']==lg for g in matches]) for lg in meta['rutas'][k]['nucleo']})
        for name in MODELS:
            pred,_=replay(packs[name],task,matches)
            for group,idx in sets.items():
                if not idx.any():
                    continue
                result=glm.measure(k,pred[idx],obs[idx])[task]
                if group=='total':
                    for col,val in result.items():
                        if abs(val-ref['modelos'][name]['ajuste'][col])>1e-10:
                            raise ValueError('No se reproduce el ajuste')
                for col,val in result.items():
                    if col=='equipos':
                        continue
                    denom = result.get('equipos',int(idx.sum()))
                    lines.append([task,group,name,int(idx.sum()),col,val,denom,
                                  round(100*val/denom,5) if col in ('top1','top3','aciertos') else ''])
    dest.mkdir(exist_ok=True,parents=True)
    with (dest/'detalle.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['objetivo','grupo','modelo','partidos','metrica','valor','unidades','porcentaje'])
        writer.writerows(lines)
    return lines


if __name__=='__main__':
    report()
