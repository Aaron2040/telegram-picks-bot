"""Genera el visor local a partir de las predicciones ya congeladas y las actas."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "resultado"


def read(p):
    return json.loads(p.read_bytes())


def render():
    chron = read(HERE.parent / "privado/r4_1/actas/cronologia.json")
    items = []
    with (OUT / "partidos.csv").open(encoding="utf-8-sig", newline="") as src:
        examples = list(zip(csv.DictReader(src), read(OUT / "escenas.json"), strict=True))
    for x, ex in reversed(examples):
        if x["id"] != ex["id"] or len(ex["escenas"]) != 5:
            raise ValueError("Los encuentros y sus simulaciones no coinciden")
        events, state = [], [0]*4
        for minute, added, _, red, side in chron[x["id"]]:
            k = red*2 + side
            state[k] += 1
            events.append([str(minute) + (f"+{added}" if added else ""), k, *state])
        if f"{state[0]}-{state[1]}" != x["real"] or sum(state[2:]) != int(x["rojas_campo"]):
            raise ValueError("Cronología inconsistente")
        x.update(i=len(items), traces=ex["escenas"] + [events])
        items.append(x)
    payload = json.dumps(items, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    template = (HERE / "visor.html.in").read_text(encoding="utf8")
    return template.replace("__JUEGOS__", payload)


if __name__ == "__main__":
    (OUT / "comparador.html").write_text(render(), encoding="utf8")
