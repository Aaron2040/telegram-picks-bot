"""Comparación histórica única de las dos versiones contra las previsiones originales."""
import csv
from collections import defaultdict
from datetime import date, datetime, timezone
from itertools import groupby
import json
import numpy as np
from .modelo import advance, multipliers, predict, require, capas
from .ajustar import HERE, PARAM, fingerprint, code
from ..r3.datos import frozen

MODELS = ('V2','X7.1','X7.2')
PRIVATE = HERE.parent/'privado'/'control-x7'


def walk(refs, truth, config):
    require(refs.keys() == truth.keys(), 'Falta un resultado')
    sigmas = config['sigma_ataque'], config['sigma_defensa']
    history = defaultdict(list)
    order = lambda g: (g.day,g.league,g.week,g.home,g.away)
    for day, group in groupby(sorted(refs, key=order), key=lambda g:g.day):
        batch = []
        cut = date.fromisoformat(day).toordinal()
        for g in group:
            ref = refs[g]
            require(ref.through < g.day and g.week >= 2, 'Corte V2 incorrecto')
            states = {}
            last = 0
            for prev, row in history[g.league]:
                if prev.week < g.week:
                    require(prev.day < day, 'Dato futuro')
                    advance(states, row, sigmas)
                    last = max(last, prev.week)
            scale = multipliers(states, g.sides, cut)
            outputs = predict(ref, config['theta'], scale)
            require(tuple(capas.leading(outputs['V2'][0],3)) == ref.top, 'Top 3 distinto')
            batch.append((g, outputs, dict(escala=scale.tolist(), ultima_jornada=last,
                         corte_base=ref.through, ultimo_estado=max((s.date for s in states.values()),default=0))))
        # Las etiquetas se incorporan en bloque después de pronosticar toda la fecha.
        for g, forecasts, info in batch:
            history[g.league].append((g,(cut,g.sides,refs[g].mu,truth[g])))
            yield g, forecasts, info


def score(mat, prob, y):
    require(all(np.isfinite(x).all() and x.min()>=0 and abs(x.sum()-1)<1e-10
                for x in (mat,prob)), 'Probabilidad inválida')
    top = capas.leading(mat,3)
    sign = int(1-np.sign(y[0]-y[1]))
    pick = int(prob.argmax())
    draw = sign==1
    require(min(prob)>0 and mat[y]>0, 'Probabilidad nula')
    stats = dict(top3=int(y in top), principal=int(y==top[0]), signo=int(pick==sign),
                 logloss=-np.log(prob[sign]), loss_marcador=-np.log(mat[y]),
                 RPS=np.square(np.cumsum(prob-np.eye(3)[sign])[:2]).mean(),
                 Brier_X=(prob[1]-draw)**2, prob_X=prob[1], favorita_X=int(pick==1),
                 acierto_X=int(pick==1 and draw), principal_11=int(top[0]==(1,1)),
                 top3_en_X=int(y in top) if draw else np.nan,
                 top3_sin_X=int(y in top) if not draw else np.nan,
                 sensibilidad_X=int(pick==1) if draw else np.nan,
                 precision_X=int(draw) if pick==1 else np.nan)
    return stats, dict(top=top, p=prob.tolist(), p_real=float(mat[y]))


def auc_blocks(idx, obs, prob, n):
    yes, no = prob[obs], prob[~obs]
    gap = yes[:,None]-no[None,:]
    pairs = idx[obs,None]*n+idx[~obs][None,:]
    wins = (gap>0)+.5*(gap==0)
    return np.bincount(pairs.ravel(),weights=wins.ravel(),minlength=n*n).reshape(n,n)


def aggregate(rows, league):
    dates, idx = np.unique([x[0].day for x in rows], return_inverse=True)
    count = len(dates)
    w = np.random.default_rng(2627).multinomial(count, np.full(count,1/count),size=10000)
    w = np.vstack([np.ones(count), w])
    obs = np.array([y[0]==y[1] for _,y,_ in rows])
    def sums(vals):
        return w @ np.bincount(idx,weights=vals,minlength=count)
    def ratio(a,b):
        return np.divide(a,b,out=np.full(len(w),np.nan),where=b>0)
    draw_pairs = sums(obs)*sums(~obs)
    cols = {}
    for model in MODELS:
        book = {}
        for k in rows[0][2][model]:
            values = np.array([s[model][k] for _,_,s in rows],float)
            book[k] = ratio(sums(np.nan_to_num(values)),sums(np.isfinite(values)))
            if k=='prob_X':
                table = auc_blocks(idx, obs, values, count)
                book['AUC_X'] = ratio(((w@table)*w).sum(1), draw_pairs)
        cols[model] = book
    for metric, base in cols['V2'].items():
        for model in MODELS[1:]:
            test = cols[model][metric]
            delta = test-base
            valid = delta[1:][np.isfinite(delta[1:])]
            lo, hi = np.quantile(valid,[.025,.975]) if len(valid) else ('','')
            number = lambda v: float(v) if np.isfinite(v) else ''
            yield dict(liga=league, modelo=model, metrica=metric, n=len(rows),
                       empates=int(obs.sum()), fechas=count, V2=number(base[0]),
                       retador=number(test[0]), delta=number(delta[0]),
                       ic025=lo, ic975=hi, remuestreos_validos=len(valid))


def main():
    config = json.loads(PARAM.read_text(encoding='utf8'))
    for name, digest in config['huellas'].items():
        require(code(name)==digest,'Ha cambiado el modelo o protocolo')
    refs, truth = frozen()
    rows, detail = [], []
    checkpoint = PRIVATE/'comparacion.json'
    require(not checkpoint.exists(), 'Examen ya realizado')
    for g, preds, info in walk(refs, truth, config):
        scores = {}
        for model, (mat,p) in preds.items():
            scores[model], info[model] = score(mat, p, truth[g])
        rows.append((g,truth[g],scores))
        detail.append(dict(partido=fingerprint(g.key), fecha=g.day, **info))
    require(len(rows)==1320 and len({g.day for g,_,_ in rows})==87, 'Corte incorrecto')
    require([sum(s['V2'][k] for _,_,s in rows) for k in ('signo','principal','top3')]==[727,125,370],
            'No se reproduce el control congelado')
    summary = list(aggregate(rows,'Total'))
    for league in sorted({g.league for g,_,_ in rows}):
        summary.extend(aggregate([row for row in rows if row[0].league==league],league))
    draws = []
    for k in range(4):
        for model in MODELS:
            hits = eligible = selected = 0
            for (_,y,_), data in zip(rows, detail, strict=True):
                match = lambda score: score[0]==score[1] and min(3,score[0])==k
                eligible += int(match(y))
                selected += int(any(match(v) for v in data[model]['top']))
                hits += int(match(y) and y in data[model]['top'])
            draws.append(dict(modelo=model,grupo=['0-0','1-1','2-2','3-3 o mayor'][k],
                              reales=eligible,selecciones=selected,aciertos=hits))
    PRIVATE.mkdir(parents=True,exist_ok=True)
    with checkpoint.open('x',encoding='utf8') as f:
        json.dump(detail,f)
    for name, dataset in [('comparacion',summary),('empates',draws)]:
        with (HERE/(name+'.csv')).open('x',encoding='utf8',newline='') as f:
            writer = csv.DictWriter(f,fieldnames=list(dataset[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(dataset)
    record = dict(utc=datetime.now(timezone.utc).isoformat(), predicciones=fingerprint(detail),
                  evaluador=code('comparar.py'), ajuste=code('ajuste.json'),
                  resumen=code('comparacion.csv'), empates=code('empates.csv'))
    with (HERE/'huellas.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(record,f,indent=2)
        f.write('\n')
    for item in summary:
        if item['liga']=='Total':
            print(item['modelo'],item['metrica'],*[round(item[k],7) if item[k]!='' else 'ND'
                  for k in ('V2','retador','delta','ic025','ic975')])


if __name__=='__main__':
    main()
