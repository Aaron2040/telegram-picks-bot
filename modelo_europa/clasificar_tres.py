"""Clasificación condicional de los 8 marcadores de Estilo y once. Experimento local.

Las frecuencias se usan como punto de partida, sin sustituirlas en la Mini App.
Los partidos cuyo resultado no estaba entre los 8 siguen contando como fallos.
"""
import csv
import json
import numpy as np
import actual as a

DEST = a.OUT.parent / ("comparativa_" + a.SEASON)
PENALTIES = [1000, 200, 50, 10]
FEATURES = ["goles", "diferencia", "empate", "cero_local", "cero_visita",
            "goleada", "uno_uno", "local_gana", "proyeccion_total",
            "proyeccion_diferencia", "remates_arco", "ritmo", "interaccion_empate",
            "ambos_marcan", "goles_extremos"]


def candidates(game):
    model = game.get("estilo", game)
    assert model["hasta"] < game["fecha"]
    rows = model["marcadores"] + model["alternativas"]
    grid = np.array([(r['local'], r['visita']) for r in rows])
    assert len(set(map(tuple, grid))) == 8
    h, v = grid.T
    total, diff = h + v, h - v
    gh, ga = np.array(model['estimacion'])[:, 0]
    on_h, on_a = np.array(model['estimacion'])[:, 2]
    pace = sum(side[1] for side in model['estimacion'])
    x = np.stack([total-3, diff, h==v, h==0, v==0, abs(diff)>=2,
                  (h==1)&(v==1), h>v, (total-3)*(gh+ga-2.7), diff*(gh-ga),
                  diff*(on_h-on_a)/3, (total-3)*(pace-25)/8,
                  (h==v)*abs(gh-ga), (h>0)&(v>0), total>=4], axis=1)
    frequency = np.log([max(1, r["veces"]) for r in rows])
    return grid, frequency, x


def dataset(games):
    grid, freq, x = map(np.array, zip(*(candidates(g) for g in games)))
    truth = np.array([[s[0] for s in g['real']] for g in games])
    return grid, freq, x, (grid == truth[:, None, :]).all(axis=2)


def logprobs(beta, freq, x):
    logits = freq + x @ beta
    return logits - np.logaddexp.reduce(logits, axis=1, keepdims=True)


def train(data, ridge):
    _, freq, x, hits = data
    if ridge is None:
        return np.zeros(x.shape[-1])
    # Sin un candidato correcto no hay etiqueta de orden, pero sí un fallo evaluable.
    def objective(b):
        lp = logprobs(b, freq, x)
        diff = np.exp(lp)*hits.any(axis=1, keepdims=True) - hits
        grad = np.einsum('ijk,ij->k', x, diff) + ridge*b
        return -lp[hits].sum() + ridge*(b@b)/2, grad
    # Regresión logística condicional por Newton con búsqueda de paso decreciente.
    b = np.zeros(x.shape[-1])
    for _ in range(70):
        cost, grad = objective(b)
        if np.linalg.norm(grad, np.inf) < 1e-5:
            return b
        probs = np.exp(logprobs(b, freq, x)) * hits.any(axis=1, keepdims=True)
        centered = x - (probs[:,:,None] * x).sum(1,keepdims=True)
        flat = centered.reshape(-1,len(b))
        curvature = flat.T @ (flat * probs.reshape(-1,1)) + ridge*np.eye(len(b))
        step = np.linalg.solve(curvature, grad)
        scale = 1.
        while scale > 1e-8 and objective(b-scale*step)[0] > cost-1e-4*scale*(grad@step):
            scale *= .5
        b -= scale*step
    raise RuntimeError("El ajuste no convergió")


def evaluate(data, beta):
    _, freq, x, hits = data
    lp = logprobs(beta, freq, x)
    order = np.argsort(-lp, axis=1, kind="stable")
    exact = np.take_along_axis(hits, order, axis=1)
    return order, dict(n=len(hits), principal=int(exact[:,0].sum()),
                       top3=int(exact[:,:3].sum()), top8=int(exact.sum()),
                       perdida_condicional=float(-lp[hits].sum()))


def before(pool, targets):
    first = min(g['fecha'] for g in targets)
    rounds = {}
    for g in targets:
        rounds[g['liga']] = min(rounds.get(g['liga'], 999), g['jornada'])
    return [g for g in pool if g['fecha'] < first and g['jornada'] < rounds.get(g['liga'],999)]


def main():
    data = json.loads(a.OUT.read_bytes())
    test = [g for g in data['games'] if g.get('real') and g.get('base') and g.get('estilo')]
    pool = before([g for g in data['historial'] if not g.get("sinPrevia")], test)
    assert not set(map(a.matchkey, test)).intersection(map(a.matchkey, pool))
    months = sorted({g['fecha'][:7] for g in pool})
    trials = {p: [] for p in [None] + PENALTIES}
    for month in months[1:]:
        val = [g for g in pool if g['fecha'].startswith(month)]
        fit = before(pool, val)
        if len(fit)<60 or len(val)<60:
            continue
        d, v = dataset(fit), dataset(val)
        for p in trials:
            _, metrics = evaluate(v, train(d,p))
            trials[p].append(dict(mes=month, anteriores=len(fit), **metrics))
    if not trials[None]:
        raise ValueError("Se necesitan meses completos de validación")
    def criterion(p):
        return (sum(r["top3"] for r in trials[p]), -sum(r["perdida_condicional"] for r in trials[p]))
    best = max(PENALTIES, key=criterion)
    # Congelar parámetros antes de leer las etiquetas del bloque final.
    params = train(dataset(pool), best)
    valid = {str(p): criterion(p)[0] for p in trials}
    details = dict(entrenamiento=len(pool), hasta=max(r['fecha'] for r in pool),
                   inicio_prueba=min(r['fecha'] for r in test), regularizacion=best,
                   parametros=dict(zip(FEATURES,params.tolist())), validacion_top3=valid,
                   n_validacion=sum(r['n'] for r in trials[None]),
                   pliegues={str(p):v for p,v in trials.items()})
    results = dataset(test)
    grid = results[0]
    initial, earlier = evaluate(results, np.zeros_like(params))
    order, trained = evaluate(results, params)
    assert np.all(initial[:,:3] == np.arange(3))
    details.update(referencia=earlier, reordenado=trained)
    DEST.mkdir(exist_ok=True, parents=True)
    (DEST/"clasificador.json").write_text(json.dumps(details,ensure_ascii=False,indent=2),encoding="utf8")
    with (DEST/"clasificador.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Liga","Jornada","Fecha","Local","Visita","Estilo y once","Reordenación","Real","Antes","Después"])
        for i,g in enumerate(test):
            actual = "–".join(str(s[0]) for s in g["real"])
            def labels(idx):
                return [f"{h}–{v}" for h,v in grid[i,idx[i,:3]]]
            old, new = labels(initial), labels(order)
            writer.writerow([g["liga"],g["jornada"],g["fecha"],g["local"],g["visita"],
                             " / ".join(old)," / ".join(new),actual,int(actual in old),int(actual in new)])
    print({k:v for k,v in details.items() if k not in ('pliegues','parametros')})

if __name__ == "__main__":
    main()
