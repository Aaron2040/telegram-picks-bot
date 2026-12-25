"""Una única prueba cronológica de R3.1. Publicación atómica en su propio directorio."""
from pathlib import Path
from itertools import groupby
from tempfile import TemporaryDirectory
import json
import numpy as np
from .. import registro as r, capas as c
from ..r2 import entrenar as common
from . import dixon_coles as dc
from .datos import frozen, require, OUT, HERE


def describe(game, ref, fitted):
    pair, rho = dc.predict(ref, fitted)
    a, p, b, q = pair
    require(ref.through < game.day and fitted.through < game.day and fitted.last_week < game.week, "Fuga temporal")
    meta = dict(**common.identity(game), corte_base=ref.through, ultimo_entrenamiento=fitted.through,
                jornada_previa_liga=fitted.last_week, anteriores=fitted.n, bajos_previos=fitted.informative,
                rho_ajustado=fitted.rho, rho=rho, limite=int(rho != fitted.rho),
                modificado=int(abs(rho)>1e-12), confianza=c.level(ref.raw),
                tramo=f"{int(max(p)*10)*10:02}–{int(max(p)*10)*10+10} %")
    for prefix, mat, prob in [("v_", a, p), ("r_", b, q)]:
        for k, val in common.render(mat, prob).items():
            meta[prefix + ("favorito" if k == "signo" else k)] = val
        for h, v in dc.LOW:
            meta[f"{prefix}p_{h}{v}"] = float(mat[h, v])
    return meta, pair


def walk(refs, real):
    require(refs.keys() == real.keys(), "Muestras diferentes")
    history, rows, matrices, probabilities, cuts = [], [], [], [], []
    for date, event in groupby(sorted(refs, key=common.by_order), key=lambda x: x.day):
        batch = []
        for (league, week), group in groupby(event, key=lambda x: (x.league, x.week)):
            matches = list(group)
            target = matches[0]
            earlier = [t for t in history if dc.eligible(target, t.game)]
            fitted = dc.fit(target, earlier)
            cuts.append(dict(fecha=date, liga=league, jornada=week, partidos=len(matches),
                             previos=fitted.n, informativos=fitted.informative,
                             hasta=fitted.through, ultima_jornada_liga=fitted.last_week, rho=fitted.rho))
            for g in matches:
                meta, pair = describe(g, refs[g], fitted)
                batch.append((g, meta, pair))
        # No se abre ninguna etiqueta de la fecha hasta completar todas sus predicciones.
        for g, meta, pair in batch:
            y = real[g]
            rows.append(common.compare(meta, pair, y))
            matrices.append(pair[2])
            probabilities.append(pair[3])
            history.append(dc.observation(g, refs[g], y))
    return rows, matrices, probabilities, cuts


def summary(rows):
    data = common.aggregate(rows)
    data["R3"] = data.pop("R2")  # Nombrar el segundo brazo del evaluador previo.
    draws = [x["real"].split("-")[0] == x["real"].split("-")[1] for x in rows]
    data["empates_reales"] = sum(draws)
    for prefix, name in [("v_", "V2"), ("r_", "R3")]:
        q = np.asarray([x[prefix+"px"] for x in rows])
        data[name].update(empates_esperados=float(q.sum()),
            empates_favoritos=sum(x[prefix+"favorito"] == "X" for x in rows),
            empates_acertados=sum(x[prefix+"favorito"] == "X" and y for x,y in zip(rows,draws)),
            brier_empate=float(np.mean((q-np.array(draws))**2)))
    return data


def low_scores(rows):
    report = []
    for h, a in dc.LOW:
        code = f"{h}-{a}"
        actual = [x["real"] == code for x in rows]
        for prefix, name in [("v_","V2"), ("r_","R3")]:
            sets = [x[prefix+"marcadores"].split(" / ") for x in rows]
            prob = np.array([x[prefix+f"p_{h}{a}"] for x in rows])
            report.append(dict(marcador=code, modelo=name, reales=sum(actual),
                esperados=float(prob.sum()), brier=float(np.mean((prob-actual)**2)),
                favorito=sum(t[0]==code for t in sets), top3=sum(code in t for t in sets),
                acierto_top1=sum(t[0]==code and y for y,t in zip(actual,sets)),
                acierto_top3=sum(code in t and y for y,t in zip(actual,sets))))
    return report


def calibration(rows):
    # Los intervalos de calibración se calculan con la probabilidad de cada modelo.
    out = []
    for prefix, name in [("v_", "V2"), ("r_", "R3")]:
        for label in ("1", "X", "2", "favorito"):
            points = []
            for x in rows:
                h,a = map(int, x["real"].split("-"))
                result = "1" if h>a else "2" if h<a else "X"
                pick = x[prefix+"favorito"] if label=="favorito" else label
                prob = x[prefix+"p"+pick.lower()]
                points.append((min(9,int(prob*10)), prob, int(result==pick)))
            for k, group in groupby(sorted(points),key=lambda t:t[0]):
                items = list(group)
                out.append(dict(modelo=name, signo=label, desde=k/10, hasta=(k+1)/10,
                           n=len(items), probabilidad=float(np.mean([x[1] for x in items])),
                           frecuencia=float(np.mean([x[2] for x in items]))))
    return out


def decide(total):
    delta = total["diferencia"]
    reasons = [k for k in ("loss1x2","lossMarcador") if delta[k]>0]
    if delta["top3"]<0:
        reasons.append("top3")
    return reasons


def evaluate(dest):
    refs, real = frozen()
    rows, matrices, probs, cuts = walk(refs, real)
    total = summary(rows)
    reference = total["V2"]
    require([reference[k+"_n"] for k in common.FIELDS[:3]]==[727,125,370],"Referencia de aciertos")
    require(np.allclose([reference[k] for k in common.FIELDS[3:]],
            [.9683610224784338,3.086100009060799,.1983769133136297],rtol=0,atol=1e-12),"Referencia de pérdidas")
    reasons = decide(total)
    rho = np.array([x["rho"] for x in rows])
    low = low_scores(rows)
    report = dict(version=dc.VERSION,utc=r.iso(r.now()),total=total,
        noviembre=summary([x for x in rows if x["fecha"]>="2026-11-01"]),
        liga_cortes=len(cuts), rho_min=float(rho.min()),rho_max=float(rho.max()),
        rho_media=float(rho.mean()), sin_ajuste=sum(1-x["modificado"] for x in rows),
        limitados=sum(x["limite"] for x in rows), bajos=low, motivos=reasons,
        filtro="descartado" if reasons else "supera el filtro histórico, requiere validación prospectiva")
    for field in ("liga", "jornada", "confianza"):
        groups = common.groups(rows, field)
        for line in groups:
            if line["modelo"]=="R2":
                line["modelo"]="R3"
        common.table(dest/(field+".csv"), groups)
    common.table(dest/"partidos.csv", rows)
    common.table(dest/"cortes.csv", cuts)
    common.table(dest/"marcadores_bajos.csv", low)
    common.table(dest/"calibracion.csv", calibration(rows))
    np.savez_compressed(dest/"r3.npz", matriz=np.asarray(matrices), probs=np.asarray(probs),
                        orden=np.array([r.gid(row) for row in rows]))
    common.serial(dest/"resumen.json", report)
    return report


def main():
    if OUT.exists():
        raise SystemExit("R3.1 ya evaluado. El resultado permanece cerrado.")
    with TemporaryDirectory(dir=HERE) as folder:
        tmp=Path(folder)/"completo"
        tmp.mkdir()
        report=evaluate(tmp)
        tmp.rename(OUT)
    print(json.dumps(report["total"],ensure_ascii=False))
    print(report["filtro"],report["motivos"])


if __name__=="__main__":
    main()
