"""Inventario de fase 0. Solo cobertura, sin ajuste ni evaluación en partidos reales."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import csv
import hashlib
import json
import platform

import numpy as np
if __package__:
    from .mercado import sin_margen
else:
    from mercado import sin_margen

HERE = Path(__file__).resolve().parent
MOD = HERE.parents[2]
HIST = MOD / "datos/footballdata"
RECENT = HERE.parent / "mercado_2627/privado"
REVIEW = HERE.parent / "historicos/revision.csv"
OUT = HERE / "entrega/fase0"
LEAGUES = dict(zip("E0 SP1 I1 D1 F1 N1 P1 B1 T1 DNK".split(), [
    "Premier League", "LaLiga", "Serie A", "Bundesliga", "Ligue 1",
    "Eredivisie", "Primeira Liga", "Bélgica", "Süper Lig", "Superliga"]))
ONE = ("AvgH", "AvgD", "AvgA")
TOTAL = ("Avg>2.5", "Avg<2.5")
METRICS = ("filas", "con_1x2", "con_ou", "ambas", "sin_ambas", "aptos", "excluidos")
FIELDS = ("temporada", "liga", "fecha", "local", "visitante", "resultado",
          "con_1x2", "con_ou", "estado", "p_1", "p_x", "p_2", "p_mas_25", "p_menos_25")


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def probs(row, columns):
    if any(not str(row.get(c, "")).strip() for c in columns):
        return None
    try:
        return sin_margen([row.get(c) for c in columns])
    except ValueError:
        return None


def classify(row, code, season, review):
    dk = code == "DNK"
    def get(key):
        return (row.get(key) or "").strip()
    if (dk and (get("Country"), get("League"), get("Season")) !=
            ("Denmark", "Superliga", f"{season}/{season+1}")) or (not dk and get("Div") != code):
        raise ValueError("Archivo de otra competición o temporada")
    try:
        d = datetime.strptime(get("Date"), "%d/%m/%Y").date()
    except ValueError:
        d = None
    day = d.isoformat() if d else ""
    home, away, hg, ag, sign = map(get, ("Home", "Away", "HG", "AG", "Res") if dk
                                   else ("HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"))
    league = LEAGUES[code]
    reason = ""
    if not d or not home or not away or home == away or d.year - (d.month < 7) != season:
        reason = "identidad_incompleta"
    result = ""
    if hg.isdigit() and ag.isdigit():
        h, a = int(hg), int(ag)
        if sign == ("H" if h > a else "A" if h < a else "D"):
            result = f"{h}-{a}"
    if not reason and not result:
        reason = "resultado_incompleto"
    p, q = probs(row, ONE), probs(row, TOTAL)
    key = league, day, home, away
    if not reason:
        if p is None or q is None:
            reason = "faltan_ambos" if p is q is None else "falta_1x2" if p is None else "falta_ou"
        elif key in review:
            reason = review[key]
    # En los excluidos no se exportan precios, probabilidades ni resultados dudosos.
    if reason == "conflicto_marcador":
        result = ""
    values = [""] * 5 if reason else [f"{v:.6f}" for v in (*p, *q)]
    return dict(zip(FIELDS, (f"{season}/{(season+1)%100:02d}", league, day, home, away, result,
                             int(p is not None), int(q is not None), reason or "apto", *values)))


def summarize(rows):
    a = sum(t["con_1x2"] for t in rows)
    b = sum(t["con_ou"] for t in rows)
    both = sum(t["con_1x2"] * t["con_ou"] for t in rows)
    reasons = Counter(t["estado"] for t in rows if t["estado"] != "apto")
    excluded = sum(reasons.values())
    return dict(filas=len(rows), con_1x2=a, con_ou=b, ambas=both,
                sin_ambas=len(rows)-both, aptos=len(rows)-excluded,
                excluidos=excluded, motivos=dict(sorted(reasons.items())))


def inventory():
    checks = {}
    def record(label, f):
        checks[label] = digest(f)
        return checks[label]
    record("historicos/revision.csv", REVIEW)
    with REVIEW.open(encoding="utf-8-sig") as f:
        issues = {(r["liga"], r["dia"], r["local"], r["visita"]):
                  "conflicto_marcador" if r["observacion"] == "marcador distinto" else "sin_cruce"
                  for r in csv.DictReader(f, delimiter=";")}
    # Fecha de cuotas sin reconciliar con el calendario, documentada en mercado_2627.
    issues[("LaLiga", "2026-10-10", "Vallecano", "Ath Bilbao")] = "fecha_en_conflicto"
    games = []
    for folder, key in ((HIST, "historico"), (RECENT, "parcial")):
        manifest = folder / "origen.jsonl"
        record(key+"/origen.jsonl", manifest)
        hashes = {}
        for line in manifest.read_text(encoding="utf-8-sig").splitlines():
            t = json.loads(line)
            name = t["archivo"] if folder == HIST else t["code"]+".csv"
            if name in hashes:
                raise ValueError("Fuente repetida")
            hashes[name] = t["sha256"]
        for code in LEAGUES:
            years = [2026] if folder == RECENT else [None] if code == "DNK" else [2023, 2024, 2025]
            for year in years:
                rel = code+".csv" if not year or folder == RECENT else f"{year%100}{year%100+1}/{code}.csv"
                path = folder / rel
                if record(key+"/"+rel, path) != hashes[rel]:
                    raise ValueError("No coincide la huella de "+rel)
                try:
                    text = path.read_text(encoding="utf-8-sig")
                except UnicodeDecodeError:
                    text = path.read_text(encoding="cp1252")
                reader = csv.DictReader(text.splitlines())
                if any(reader.fieldnames.count(k) > 1 for k in ONE+TOTAL):
                    raise ValueError("Columnas de mercado ambiguas")
                for r in reader:
                    season = year if year else int(r["Season"][:4])
                    if season not in (2023, 2024, 2025, 2026) or (season == 2026) != (folder == RECENT):
                        raise ValueError("Temporada fuera de alcance")
                    games.append(classify(r, code, season, issues))
    order = ("temporada", "liga", "fecha", "local", "visitante")
    games.sort(key=lambda t:tuple(t[k] for k in order))
    keys = [tuple(t[k] for k in order) for t in games]
    if len(keys) != len(set(keys)):
        raise ValueError("Identidad duplicada")
    by = {}
    for season in ("2023/24", "2024/25", "2025/26", "2026/27"):
        rows = [g for g in games if g["temporada"] == season]
        by[season] = {"total":summarize(rows), "ligas":{n:summarize([t for t in rows if t["liga"]==n])
                                                        for n in LEAGUES.values()}}
        if not all(t["filas"] for t in by[season]["ligas"].values()):
            raise ValueError("Cobertura de ligas incompleta")
    summary = dict(fase=0, estado="preparado_sin_evaluacion", columnas=ONE+TOTAL,
                   historico=summarize([g for g in games if g["temporada"] != "2026/27"]),
                   temporadas=by, intervalos=None, motivo_intervalos="Censo de cobertura, sin inferencia de rendimiento.",
                   versiones={"python":platform.python_version(), "numpy":np.__version__}, sha256=checks)
    return games, summary


if __name__ == "__main__":
    rows, summary = inventory()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT/"partidos.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (OUT/"resumen.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n",
                                    encoding="utf-8", newline="\n")
    print("Histórico", summary["historico"])
    for label, values in summary["temporadas"].items():
        print(label, values["total"])
