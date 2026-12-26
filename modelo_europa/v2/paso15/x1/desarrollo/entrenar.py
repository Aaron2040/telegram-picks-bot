"""Ajuste exploratorio y exportación reproducible del núcleo y X1, solo en desarrollo."""
from pathlib import Path
from hashlib import sha256
import os
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[name] = '1'

import json
import numpy as np
from . import cobertura as cov, modelo as glm

HERE = Path(__file__).resolve().parent
FROZEN = HERE.parent/'entrega'/'desarrollo'
DEFAULT = HERE.parent/'revision_local'/'desarrollo'
MODELS = ('nucleo','X1a','X1b')


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,
                             separators=(',',':')).encode()).hexdigest()


def write(dest,obj):
    dest.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,sort_keys=True,
                              separators=(',',':'))+'\n',encoding='utf8',newline='\n')


def selected(model,games,reference=None):
    blocks = model['bloques']
    mask = np.asarray([g['lg'] in model['ligas'] and
                       all(b in g['features'] for b in blocks) for g in games])
    if not mask.all() and reference is None:
        raise ValueError('Falta núcleo de respaldo')
    out = reference.copy() if reference is not None else np.empty((len(games),2))
    out[mask] = glm.predict(model,[g for g,ok in zip(games,mask) if ok])
    return out,mask


def replay(frozen,goal,games):
    key = frozen['seleccion'][goal]
    level = frozen['componentes'][key]
    ref = None
    if level['bloques']:
        ref = glm.predict(frozen['componentes'][frozen['respaldo'][goal]],games)
    return selected(level,games,ref)


def build(rows,meta):
    if {g['y'] for g in rows}!={2023,2024}:
        raise ValueError('Solo desarrollo y ajuste')
    rules = dict(entrenamiento='2023/24',ajuste='2024/25',protocolo_sha256=sha256(
        (HERE/'PROTOCOLO.md').read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
        rejilla=list(glm.GRID),corte='día anterior',prior='efecto de club ausente fijado a cero',
        seleccion='mínimo log loss para 1X2 y marcador, MAE para el resto. Empates a 12 decimales favorecen mayor L2',
        matriz='Poisson independiente, 0 a 49, tolerancia 1e-12, log loss exacto sin truncar',
        soporte=digest(meta),datos_deportivos=digest([[g['day'].isoformat(),g['lg'],g['teams'],g['actual']]
                                                     for g in rows]))
    packs = {n:dict(modelo=n,reglas=rules,seleccion={},respaldo={},componentes={}) for n in MODELS}
    evaluation = {}
    for k in cov.TARGETS:
        route = meta['rutas'][k]
        games = [g for g in rows if g['lg'] in route['nucleo'] and k in g['actual']]
        train = [g for g in games if g['y']==2023]
        tune = [g for g in games if g['y']==2024]
        obs = np.asarray([g['actual'][k] for g in tune],float)
        goals = [k,'signo','marcador'] if k=='goles' else [k]
        common = np.asarray([g['lg'] in route['ligas'] and cov.usable(g,k,route['X1b']) for g in tune])
        for task in goals:
            evaluation[task] = dict(n=len(tune),con_bloque=int(common.sum()),respaldo=int((~common).sum()),
                muestra=digest([[g['lg'],g['day'].isoformat(),g['teams']] for g in tune]),modelos={})
        base = {}
        for name in MODELS:
            blocks = [] if name=='nucleo' else route[name]
            pool = train if not blocks else [g for g in train if g['lg'] in route['ligas'] and
                                            cov.usable(g,k,blocks)]
            if not pool or not common.any():
                raise ValueError('Sin soporte '+k)
            runs = {task:[] for task in goals}
            for candidate in glm.train(pool,k,blocks):
                for task in goals:
                    pred,mask = selected(candidate,tune,base.get(task))
                    if blocks and not np.array_equal(mask,common):
                        raise ValueError('Muestra no emparejada')
                    metrics = glm.measure(k,pred,obs)[task]
                    loss = metrics['logloss' if task in ('signo','marcador') else 'mae']
                    runs[task].append((loss,candidate,pred,metrics))
            for task in goals:
                _,best,pred,scores = min(runs[task],key=lambda r:(round(r[0],12),-r[1]['lambda_l2']))
                pack = packs[name]
                ref = digest(best)
                pack['componentes'][ref] = best
                pack['seleccion'][task] = ref
                if blocks:
                    prior = packs['nucleo']['seleccion'][task]
                    pack['respaldo'][task] = prior
                    pack['componentes'][prior] = packs['nucleo']['componentes'][prior]
                else:
                    base[task] = pred
                if not np.array_equal(replay(pack,task,tune)[0],pred):
                    raise ValueError('No se reproduce la selección')
                evaluation[task]['modelos'][name] = dict(ajuste=scores,n_entrenamiento=len(pool),
                    lambda_l2=best['lambda_l2'],con_bloque=glm.measure(k,pred[common],obs[common])[task],
                    candidatos={str(c['lambda_l2']):value for value,c,_,_ in runs[task]})
        print(k,len(train),len(tune),int(common.sum()),flush=True)
    return packs,evaluation


def run(dest=DEFAULT):
    rows,meta = cov.audit()
    if meta!=json.loads((cov.OUT/'cobertura.json').read_bytes()):
        raise ValueError('Los datos cambiaron después de la auditoría')
    packs,evaluation = build(rows,meta)
    dest.mkdir(exist_ok=True,parents=True)
    for name,pack in packs.items():
        write(dest/(name+'.json'),pack)
    write(dest/'ajuste.json',evaluation)
    return evaluation


if __name__=='__main__':
    run()
