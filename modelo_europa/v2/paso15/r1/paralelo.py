"""R1 prospectivo en un registro distinto, sin modificar el generador ni el registro V2."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from .. import registro as r, capas as c, protocolo
from ..r2 import entrenar as common
from .evaluar import OUT, HERE, summarize, decide
from .matriz import Forecast, VERSION, TOL, check

PRIVATE = r.REG.parent/"r1_1"
FILE = PRIVATE/"previas.jsonl"
DECISION = PRIVATE/"decision.jsonl"


def inputs(base):
    v=base["V2"]
    cal=base["V2_cal"]
    check(v["version"]=="V2-combinada-paso14" and cal["version"]=="V2-T080","Referencia distinta")
    p=c.calibrated(v["probabilidad"])
    check(np.max(abs(np.array(p)-cal["probabilidad"]))<TOL,"Terna no reproducible")
    mu=[x[0] for x in v["estimacion"]]
    check(c.leading(c.poisson(mu),3)==[(x["local"],x["visita"]) for x in v["marcadores"][:3]],
          "No coincide el top 3 de referencia")
    return mu,p


def build(base, agenda, clock):
    if "V2_cal" not in base or agenda.get(tuple(base["partido"]))!=base["inicio"]:
        return None
    before=clock()
    if not r.before(before,base["inicio"]):
        return None
    times=[r.parse(t) for t in (base["emitido"],base["V2_cal"]["emitido"])]
    check(all(t<=before and r.before(t,base["inicio"]) for t in times),"Referencia sin hora previa")
    check(base["V2"]["hasta"]<base["partido"][1],"Corte no admisible")
    mu,p=inputs(base)
    forecast=Forecast.build(mu,base["V2"]["probabilidad"])
    view=forecast.panel()
    check(np.max(abs(np.array(view["probabilidad"])-p))<TOL,"Proyección inválida")
    stamp=clock()
    if not r.before(stamp,base["inicio"]):
        return None
    return dict(id=base["id"],partido=base["partido"],inicio=base["inicio"],version=VERSION,
                emitido=r.iso(stamp),emitido_v2=base["V2_cal"]["emitido"],hasta=base["V2"]["hasta"],
                v2_goles=mu,v2_probabilidad=p,panel=view,matriz=forecast.grid.tolist())


def registered():
    rows=r.records(FILE)
    for batch in r.lotes():
        rows.extend(r.records(batch/'r1.jsonl'))
    check(len({x['id'] for x in rows})==len(rows),'Emisión R1 duplicada')
    return rows


def emit(path,bases,sched,prior_ids,clock=r.now):
    with r.lock(path):
        previous=registered() if path==FILE else r.records(path)
        seen={row["id"] for row in previous}
        check(len(seen)==len(previous),"Registro R1 duplicado")
        batch=[]
        for key,b in bases.items():
            if key in seen or key in prior_ids:
                continue
            row=build(b,sched,clock)
            if row:
                batch.append(row)
        now=clock()
        check(all(r.before(now,x["inicio"]) for x in batch),"Cambió la fecha durante la emisión")
        r.append(path,batch)
        return len(batch)


def assess(trials,bases,final,excluded,now):
    pairs=[]
    check(len(trials)==len({t["id"] for t in trials}),"Pares duplicados")
    for t in trials:
        k=t["id"]
        if k not in final or k in excluded or k not in bases:
            continue
        b=bases[k]
        if b["inicio"]!=t["inicio"] or tuple(b["partido"])!=tuple(t["partido"]):
            continue
        check(r.parse(t["inicio"])<now and r.before(r.parse(t["emitido"]),t["inicio"]),"Horario inválido")
        check(t["version"]==VERSION and t["emitido_v2"]==b["V2_cal"]["emitido"],"Emisión incompatible")
        mu,p=inputs(b)
        check(t["v2_goles"]==mu and t["v2_probabilidad"]==p,"Referencia modificada")
        a=c.poisson(mu)
        q=np.array(t["matriz"])
        pr=np.bincount(c.MASK.ravel(),q.ravel(),minlength=3)
        check(np.max(abs(pr-p))<TOL and c.leading(q,3)==c.leading(a,3),"Previa no verificable")
        meta={"fecha":t["inicio"][:10]}
        for prefix,mat,probs in [("v_",a,p),("r_",q,pr)]:
            col=common.render(mat,probs)
            meta[prefix+"favorito"]=col["signo"]
            meta[prefix+"marcadores"]=col["marcadores"]
        pairs.append(common.compare(meta,(a,np.asarray(p),q,pr),tuple(final[k])))
    if len(pairs)<300 or len({x['fecha'] for x in pairs})<2:
        return dict(n=len(pairs),estado="pendiente")
    total=summarize(pairs)
    # El ruido de coma flotante en un 1X2 idéntico nunca permite promover.
    eligible=not decide(total) and any(total["ic95"][k][1]<-TOL for k in ("loss1x2","lossMarcador"))
    return dict(n=len(pairs),estado="revisión manual" if eligible else "descartado",total=total)


def run(write=False):
    manifest=json.loads((HERE/"version.json").read_bytes())
    check(all(hashlib.sha256((HERE/k).read_bytes()).hexdigest()==h for k,h in manifest.items()),"Cambió la versión")
    report=json.loads((OUT/"resumen.json").read_bytes())
    check(report["version"]==VERSION and not report["motivos"] and not decide(report["total"]),"No pasa el filtro")
    if r.records(DECISION):
        return r.records(DECISION)[0]
    for batch in r.lotes():
        decision=batch/'decision_r1.json'
        if decision.is_file():return json.loads(decision.read_bytes())
    check(list(protocolo.state(protocolo.history()).values()).count("retador")<3,"No hay plaza para R1")
    bases=r.wide(r.records())
    last=r.lotes()[-1]
    final=json.loads((last/"finales.json").read_bytes())
    excluded=set(json.loads((last/"excluidos.json").read_bytes()))
    past={x["id"] for x in json.loads((OUT/"previas.json").read_bytes())}
    prior=registered()
    check(not any(x["id"] in past for x in prior),"No se admite el histórico en la prueba limpia")
    result=assess(prior,bases,final,excluded,r.now())
    if write and result["estado"]!="pendiente":
        with r.lock(DECISION):
            if not r.records(DECISION):
                r.append(DECISION,[dict(result,utc=r.iso(r.now()))])
        return result
    enabled=json.loads((HERE/"config.json").read_bytes())["registro_paralelo"]
    if write and enabled and r.flags()["registro"]:
        PRIVATE.mkdir(parents=True,exist_ok=True)
        result["nuevos"]=emit(FILE,bases,r.calendar(),past|set(final)|excluded)
    result["registrados"]=len(registered())
    return result


if __name__=="__main__":
    print(json.dumps(run("--emitir" in sys.argv),ensure_ascii=False))
