"""Lectura del mismo conjunto congelado que el ensayo R2. No se entrena la base."""
import csv
from pathlib import Path
import numpy as np
from .. import capas as c, registro as r
from ..r2.datos import RATES, Fixture, Ref, require, sign_probs

HERE = Path(__file__).resolve().parent
OUT = HERE / "resultado"
PREVIOUS = HERE.parent / "r2/resultado/partidos.csv"


def frozen():
    flags = r.flags()
    require(flags["calibrar"] and not flags["goles"] and not flags["top3"], "Ha cambiado la referencia")
    games, panel = r.source()
    real = {}
    for g in games:
        if g.get("real") is None or int(g["jornada"]) < 2:
            continue
        fixture = Fixture(*r.ident(g))
        require(fixture not in real, "Identidad duplicada")
        real[fixture] = tuple(int(side[0]) for side in g["real"])
    with PREVIOUS.open(encoding="utf-8-sig", newline="") as f:
        previous = list(csv.DictReader(f))
    pairs = {Fixture(*r.ident(dict(x, jornada=int(x["jornada"])))): x for x in previous}
    require(len(real) == len(previous) == len(pairs) == 1320 and real.keys() == pairs.keys(),
            "No coinciden exactamente los 1.320 partidos de referencia")
    with np.load(RATES, allow_pickle=False) as f:
        arrays = {k: f[k] for k in ("fecha", "liga", "equipos", "jornada", "real",
                                    "V2_panel_goles", "V2_uefa_goles")}
    refs = {}
    for i, week in enumerate(arrays["jornada"]):
        g = Fixture(str(arrays["liga"][i]), str(arrays["fecha"][i]), int(week), *map(str, arrays["equipos"][i]))
        require(g not in refs and g in pairs, "Cruce inválido")
        gold = pairs[g]
        require(real[g] == tuple(arrays["real"][i]) == tuple(map(int, gold["real"].split("-"))),
                "Discrepancia en el resultado")
        z = panel[g.key]
        require(z["hasta"] < z["corte"] == g.day and z["hasta"] == gold["corte_base"], "Corte incompatible")
        mu = tuple(float(v[0]) for v in z["estimacion"])
        uefa = tuple(map(float, arrays["V2_uefa_goles"][i]))
        raw = tuple(z["probabilidad"])
        top = tuple((t["local"], t["visita"]) for t in z["marcadores"][:3])
        prior_top = tuple(tuple(map(int, s.split("-"))) for s in gold["v_marcadores"].split(" / "))
        require(np.allclose(mu, arrays["V2_panel_goles"][i], atol=1e-9, rtol=0), "Intensidades diferentes")
        require(np.allclose(sign_probs(c.poisson(uefa)), raw, atol=1e-9, rtol=0), "Terna UEFA diferente")
        require(np.allclose(c.calibrated(raw), [float(gold["v_"+k]) for k in ("p1", "px", "p2")],
                            atol=1e-12, rtol=0), "Cambió la terna activa")
        require(tuple(c.leading(c.poisson(mu), 3)) == top == prior_top, "Cambió la lista de marcadores")
        refs[g] = Ref(mu, uefa, raw, top, z["hasta"])
    require(refs.keys() == real.keys(), "Falta alguna referencia")
    return refs, real
