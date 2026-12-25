"""R4.1. Una ejecución retrospectiva con las dos ramas de V2 congeladas."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json
import numpy as np
from . import motor as m,ajuste as f
from .. import capas as c,registro as r
from ..r3.datos import frozen,sign_probs,require
from ..r2 import entrenar as common

HERE=Path(__file__).resolve().parent
OUT=HERE/'resultado'
CACHE=r.REG.parent/'r4_1'/'actas'/'cronologia.json'


def describe(job):
    # No hay etiqueta, secuencia real ni estadísticas finales en los argumentos.
    g,ref,red,params,cut,seed=job
    require(ref.through<g.day and g.week>=2,"Referencia posterior")
    a=c.poisson(ref.mu)
    p=np.array(c.calibrated(ref.raw))
    grids,stages,border=m.propagate([ref.mu,ref.uefa],red,params)
    b=grids[0]
    q=np.array(c.calibrated(sign_probs(grids[1])))
    if np.max(abs(params.beta))==0:
        require(np.max(abs(a-b))<1e-10 and max(abs(p-q))<1e-10,"Referencia neutral distinta")
        b=a.copy();q=p.copy()
    hist,count,traces,ht=m.simulate(ref.mu,red,params,seed)
    require(abs(q.sum()-1)<1e-12 and min(q)>0 and abs(b.sum()-1)<1e-12,"Probabilidad")
    sampled=hist/m.SIZE
    meta=dict(**common.identity(g),id=r.gid(common.identity(g)),corte_base=ref.through,
        confianza=c.level(ref.raw),corte=cut,rojas_previas_local=red[0],rojas_previas_visita=red[1],
        borde=border,error_max_celda=float(abs(sampled-b).max()),
        error_max_signo_crudo=float(abs(sign_probs(sampled)-sign_probs(b)).max()))
    for prefix,mat,pr in [("v_",a,p),("r_",b,q)]:
        for k,x in common.render(mat,pr).items():
            meta[prefix+("favorito" if k=="signo" else k)]=x
        meta[prefix+"mas25"]=float(mat[np.add.outer(c.AX,c.AX)>2].sum())
        meta[prefix+"ambos"]=float(mat[1:,1:].sum())
    example=dict(**common.identity(g),id=meta["id"],semilla=seed,escenas=traces,
                 goles_descanso=ht,esperados_por_tramo=[[float(row.sum(axis=k)@c.AX) for k in (1,0)] for row in stages],
                 marcadores=[[h,t,float(b[h,t]),int(hist[h,t])] for h,t in c.leading(b,5)])
    return meta,(a,p,b,q),grids[1],hist,count,example


def summarize(rows):
    data=common.aggregate(rows)
    data["R4"]=data.pop("R2")
    data["empates_reales"]=sum(x["real"].split("-")[0]==x["real"].split("-")[1] for x in rows)
    for prefix,name in [("v_","V2"),("r_","R4")]:
        data[name].update(empates_esperados=sum(x[prefix+"px"] for x in rows),
            empates_favoritos=sum(x[prefix+"favorito"]=="X" for x in rows),
            empates_acertados=sum(x[prefix+"favorito"]=="X" and bool(x[prefix+"signo"]) for x in rows),
            goles_medios=float(np.mean([x[prefix+"goles_local"]+x[prefix+"goles_visita"] for x in rows])),
            unos=sum(x[prefix+"marcadores"].split(" / ")[0]=="1-1" for x in rows))
    return data


def decide(total):
    delta=total["diferencia"]
    fail=[k for k in ("loss1x2","lossMarcador") if delta[k]>1e-12]
    if delta["top3"]<0:fail.append("top3")
    return fail


def schedule():
    refs,real=frozen()
    archive=json.loads(CACHE.read_bytes())
    require(len(archive)==len(refs)==1320,"Falta cronología")
    timelines={g:archive[r.gid(common.identity(g))] for g in refs}
    params,rank=f.walk(refs,timelines)
    v2=json.loads(r.V2.read_bytes())['juegos']
    red={r.ident(x):tuple(float(side[6]) for side in x["estimacion"]) for x in v2.values()}
    seeds={r.ident(x):int.from_bytes(hashlib.blake2s(k.encode(),digest_size=5).digest(),"big") for k,x in v2.items()}
    work=[(g,refs[g],red[g.key],par,cut,seeds[g.key]) for g,par,cut in params]
    return work,rank,real,timelines


def evaluate(dest):
    work,rank,real,timelines=schedule()
    print(f"Cortes {len(rank)} para {len(work)} previas",flush=True)
    predicted=[]
    with ProcessPoolExecutor(max_workers=4) as executor:
        for i,result in enumerate(executor.map(describe,work,chunksize=6),1):
            predicted.append(result)
            if i%220==0:print("Calculados",i,flush=True)
    rows=[];matrices=[];uefa=[];freq=[];time=[];examples=[]
    for job,out in zip(work,predicted,strict=True):
        game=job[0]
        meta,pair,grid,counts,minutes,example=out
        ev=timelines[game]
        row=common.compare(meta,pair,real[game])
        row["rojas_campo"]=sum(e[3] for e in ev)
        row["descanso"]="-".join(str(sum(e[0]<=45 and not e[3] and e[4]==j for e in ev)) for j in (0,1))
        row["hasta"]=rank[meta["corte"]]["hasta"]
        row["anteriores"]=rank[meta["corte"]]["anteriores"]
        rows.append(row);matrices.append(pair[2]);uefa.append(grid);freq.append(counts);time.append(minutes);examples.append(example)
    total=summarize(rows)
    v=total["V2"]
    require([v[k+"_n"] for k in common.FIELDS[:3]]==[727,125,370],"Control de aciertos")
    require(np.allclose([v[k] for k in common.FIELDS[3:]],[.9683610224784338,3.086100009060799,.1983769133136297],
                        atol=1e-12,rtol=0),"Control de pérdidas")
    reasons=decide(total)
    report=dict(version=m.VERSION,utc=r.iso(r.now()),total=total,
       noviembre=summarize([x for x in rows if x["fecha"]>="2026-11-01"]),
       con_roja=summarize([x for x in rows if x["rojas_campo"]]),
       sin_roja=summarize([x for x in rows if not x["rojas_campo"]]),
       cortes=len(rank),sin_historial=sum(x["anteriores"]==0 for x in rows),escenarios=m.SIZE*len(rows),
       masa_limite=max(x["borde"] for x in rows),error_muestreo=max(x["error_max_celda"] for x in rows),
       error_medio_muestreo=float(np.mean([x["error_max_celda"] for x in rows])),
       motivos=reasons,filtro="descartado" if reasons else "supera el filtro histórico, requiere validación prospectiva")
    for field in ("liga","jornada","confianza"):
        groups=common.groups(rows,field)
        for line in groups:
            if line["modelo"]=="R2":line["modelo"]="R4"
        common.table(dest/(field+".csv"),groups)
    common.table(dest/"partidos.csv",rows)
    common.table(dest/"cortes.csv",rank)
    common.serial(dest/"escenas.json",examples)
    common.serial(dest/"resumen.json",report)
    np.savez_compressed(dest/"r4.npz",matriz=matrices,uefa=uefa,frecuencias=freq,minutos=time,
                        orden=np.array([x["id"] for x in rows]))
    return report


def main():
    if OUT.exists():raise SystemExit("R4.1 ya evaluado. Consultar los resultados sin repetir el ensayo.")
    with TemporaryDirectory(dir=HERE) as folder:
        tmp=Path(folder)/"completo"
        tmp.mkdir()
        report=evaluate(tmp)
        tmp.rename(OUT)
    print(json.dumps(report["total"],ensure_ascii=False))
    print(report["filtro"],report["motivos"])


if __name__=="__main__":main()
