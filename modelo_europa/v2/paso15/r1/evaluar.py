"""Prueba cerrada R1.1 en el archivo de V2. Las etiquetas solo intervienen al puntuar."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import numpy as np
from .. import capas as c, registro as r
from ..r2 import entrenar as common
from ..r3.datos import frozen
from .matriz import Forecast, SIZE, VERSION, TOL, check, events, signs

HERE = Path(__file__).resolve().parent
OUT = HERE / "resultado"


def seeds_and_rates():
    panel = json.loads(r.V2.read_bytes())["juegos"]
    return {r.ident(x):(int.from_bytes(hashlib.blake2s(key.encode(),digest_size=5).digest(),"big"),
                         x["estimacion"]) for key,x in panel.items()}


def simulate(forecast, seed, estimate):
    samples = forecast.draws(seed)
    codes = samples[:,0]*len(c.AX)+samples[:,1]
    counts = np.bincount(codes,minlength=c.MASK.size).reshape(c.MASK.shape)
    check(counts.sum()==SIZE,"Presupuesto")
    grid = counts/SIZE
    view = forecast.panel()
    for score in view["marcadores"]:
        h,a = score["local"],score["visita"]
        indices = np.flatnonzero(codes==len(c.AX)*h+a)
        score["escenario"] = int(indices[0])+1 if len(indices) else None
        score["frecuencia"] = int(counts[h,a])
        if len(indices):
            scene = forecast.scene(seed,score["escenario"],estimate)
            check(tuple(scene[:,0])==(h,a),"Escena y marcador incompatibles")
    view["simulacion"] = dict(n=SIZE,semilla=seed,probabilidad=signs(grid).tolist(),
                              primeros=samples[:8].tolist(),**events(grid))
    return counts.astype(np.int32), view


def describe(g,ref,seed,estimate):
    check(ref.through<g.day and g.week>=2,"Corte inadecuado")
    a = c.poisson(ref.mu)
    p = np.asarray(c.calibrated(ref.raw))
    forecast = Forecast.build(ref.mu,ref.raw)
    b = forecast.grid
    counts, view = simulate(forecast,seed,estimate)
    q = np.asarray(view["probabilidad"])
    check(max(abs(q-p))<TOL and np.argmax(p)==np.argmax(q),"El signo no coincide")
    check(tuple(c.leading(b,3))==ref.top,"Cambio de top 3")
    # La distribución de escenas previa solo sirve como referencia descriptiva.
    scene_base = c.align(a,p)
    meta = dict(**common.identity(g),corte_base=ref.through,confianza=c.level(ref.raw),
                iteraciones=forecast.iterations,orden_vinculante=int(forecast.iterations>0),
                error_1x2=float(max(abs(q-p))),error_masa=float(abs(b.sum()-1)),
                variacion_total=float(abs(b-a).sum()/2),
                diferencia_lista_escenas_v2=float(abs(a-scene_base).sum()/2),
                error_muestreo_1x2=float(max(abs(q-np.asarray(view["simulacion"]["probabilidad"])))))
    for prefix,mat,prob,grid in [("v_",a,p,scene_base),("r_",b,q,b)]:
        for k,val in common.render(mat,prob).items():
            meta[prefix+("favorito" if k=="signo" else k)]=val
        meta.update({prefix+k:v for k,v in events(grid).items()})
        ranking=c.leading(mat,5)
        for ix,cell in enumerate(ranking,1):
            meta[f"{prefix}exacto{ix}"] = "%d-%d"%cell
            meta[f"{prefix}prob{ix}"] = float(mat[cell])
        meta[prefix+"casi_empate"] = int(mat[ranking[0]]-mat[ranking[1]]<.0001)
    for k in ("mas25","ambos"):
        meta["sim_"+k]=view["simulacion"][k]
    view.update(common.identity(g),id=r.gid(meta),hasta=ref.through)
    return meta,(a,p,b,q),counts,view


def summarize(rows):
    data=common.aggregate(rows)
    data["R1"]=data.pop("R2")
    data["sin_separacion_clara"] = {k:sum(x[p+"casi_empate"] for x in rows)
                                    for k,p in (("V2","v_"),("R1","r_"))}
    data["mejor_marcador"]=sum(x["r_lossMarcador"]+TOL<x["v_lossMarcador"] for x in rows)
    data["peor_marcador"]=sum(x["r_lossMarcador"]>x["v_lossMarcador"]+TOL for x in rows)
    return data


def binary(rows):
    output=[]
    for key in ("mas25","ambos"):
        target=np.array([x[key+"_real"] for x in rows],int)
        for prefix,name in [("v_","V2 escenas"),("r_","R1")]:
            p=np.array([x[prefix+key] for x in rows])
            output.append(dict(evento=key,modelo=name,n=len(rows),positivos=int(target.sum()),
                previstos=float(p.sum()),aciertos=int(((p>=.5)==target).sum()),
                brier=float(np.mean((target-p)**2)),
                logloss=float(-np.log(np.where(target,p,1-p)).mean())))
    return output


def decide(total):
    delta=total["diferencia"]
    reasons=[k for k in ("loss1x2","lossMarcador") if delta[k]>TOL]
    reasons.extend(k for k in ("top1","top3") if delta[k]<0)
    return reasons


def evaluate(dest):
    refs,real=frozen()
    auxiliary=seeds_and_rates()
    pending=[]
    for g in sorted(refs,key=common.by_order):
        pending.append((g,*describe(g,refs[g],*auxiliary[g.key])))
    # No se pasan resultados a la proyección ni al generador de escenas.
    rows=[]; matrices=[]; counts=[]; views=[]
    for g,meta,pair,freq,view in pending:
        y=real[g]
        row=common.compare(meta,pair,y)
        row.update(mas25_real=int(sum(y)>=3),ambos_real=int(min(y)>0))
        rows.append(row)
        matrices.append(pair[2])
        counts.append(freq)
        views.append(view)
    total=summarize(rows)
    v=total["V2"]
    check([v[k+"_n"] for k in common.FIELDS[:3]]==[727,125,370],"Referencia de aciertos")
    check(np.allclose([v[k] for k in common.FIELDS[3:]],
           [.9683610224784338,3.086100009060799,.1983769133136297],rtol=0,atol=TOL),"Referencia de pérdidas")
    reasons=decide(total)
    report=dict(version=VERSION,utc=r.iso(r.now()),total=total,
        noviembre=summarize([x for x in rows if x["fecha"]>="2026-11-01"]),
        orden_vinculante=sum(x["orden_vinculante"] for x in rows),
        error_max_1x2=max(x["error_1x2"] for x in rows),
        error_max_masa=max(x["error_masa"] for x in rows),
        error_max_muestreo=max(x["error_muestreo_1x2"] for x in rows),
        distribuciones=dict(variacion_total=float(np.mean([x["variacion_total"] for x in rows])),
             distancia_lista_escenas_v2=float(np.mean([x["diferencia_lista_escenas_v2"] for x in rows]))),
        goles={m:float(np.mean([x[p+"goles_local"]+x[p+"goles_visita"] for x in rows]))
               for m,p in (("V2","v_"),("R1","r_"))},
        goles_reales=float(np.mean([sum(y) for y in real.values()])),
        eventos=binary(rows), simulaciones=SIZE*len(rows), motivos=reasons,
        filtro="descartado" if reasons else "supera el filtro histórico, requiere validación prospectiva")
    common.table(dest/"partidos.csv",rows)
    common.table(dest/"eventos.csv",report["eventos"])
    for field in ("liga","confianza","jornada"):
        by=common.groups(rows,field)
        for line in by:
            if line["modelo"]=="R2":
                line["modelo"]="R1"
        common.table(dest/(field+".csv"),by)
    np.savez_compressed(dest/"r1.npz",matriz=np.asarray(matrices),frecuencias=np.asarray(counts),
                        orden=np.array([x["id"] for x in views]))
    common.serial(dest/"previas.json",views)
    common.serial(dest/"resumen.json",report)
    return report


def main():
    if OUT.exists():
        raise SystemExit("Prueba cerrada. Consultar resultado/resumen.json.")
    with TemporaryDirectory(dir=HERE) as folder:
        tmp=Path(folder)/"completo"
        tmp.mkdir()
        report=evaluate(tmp)
        tmp.rename(OUT)
    print(json.dumps(report["total"],ensure_ascii=False))
    print(report["filtro"],report["motivos"])


if __name__=="__main__":
    main()
