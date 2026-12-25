"""Control de cobertura, recuentos y estabilidad por fechas. No selecciona modelos."""
from evaluacion import intervals
from senales import *

def main():
    samples=read(OUT/'comparacion.json')
    inputs=read(OUT/'previsiones_auditoria.json')
    def key(p):return tuple(p[t] for t in ['fecha','liga','local','visita'])
    history={key(g):g['historial'] for g in inputs}
    with (OUT/'partidos.csv').open(encoding='utf-8-sig') as fp:
        rows=list(csv.DictReader(fp,delimiter=';'))
    assert len(set(key(r) for r in rows))==len(rows)==1320
    observed={key(r):np.full((2,10),np.nan) for r in rows}
    with (OUT/'estadisticas_por_equipo.csv').open(encoding='utf-8-sig') as fp:
        for item in csv.DictReader(fp,delimiter=';'):
            side=int(item['equipo']==item['visita'])
            j=MARKETS.index(item['estadistica'])
            assert np.isnan(observed[key(item)][side,j])
            observed[key(item)][side,j]=float(item['observado'])
    assert np.isfinite(list(observed.values())).all()
    result={}
    for name,s in samples.items():
        ref=s['referencia']
        group=[r for r in rows if r[ref] and s['inicio']<=r['fecha']<=s['fin']]
        assert len(group)==s['n']
        dates,ids=np.unique([r['fecha'] for r in group],return_inverse=True)
        mults=np.random.default_rng(ev.SEED).multinomial(len(dates),np.full(len(dates),1/len(dates)),size=ev.B)
        covered=np.array([min(v[k] for v in history[key(r)] for k in ('calidad','presion','tactica'))>=5 for r in group])
        review={}
        for code in [ref,*LABELS]:
            hit=np.array([r['final'] in r[code].split(' / ') for r in group])
            assert int(hit.sum())==s['modelos'][code]['aciertos'][1]
            review[code]=dict(n_cinco=int(covered.sum()),aciertos_cinco=int(hit[covered].sum()))
            opp=s['modelos'][code]['por_equipo']
            review[code]['aciertos_sin_rojas']=sum(opp[t]['exactos'] for t in MARKETS if t!='Rojas')
            review[code]['n_sin_rojas']=s['n']*18
            if code==ref:continue
            baseline=np.array([r['final'] in r[ref].split(' / ') for r in group])
            raw=np.column_stack([hit.astype(float),baseline.astype(float),covered.astype(float)])
            paired=(raw[:,0]-raw[:,1])*raw[:,2]
            scale=np.bincount(ids,weights=raw[:,2])
            den=mults@scale
            num=mults@np.bincount(ids,weights=paired)
            review[code]['ic_cinco']=np.quantile(num[den>0]/den[den>0],[.025,.975]).tolist()
            review[code]['ligas']={}
            for l in LEAGUES:
                pos=np.array([r['liga']==l for r in group])
                review[code]['ligas'][l]=[int(pos.sum()),int(hit[pos].sum()),int(baseline[pos].sum())]
        result[name]=review
        print(name,{k:(v['n_cinco'],v['aciertos_cinco'],v['aciertos_sin_rojas']) for k,v in review.items()})
    write('historial_comparable.json',result)
    assert safeguard()==read(OUT/'integridad.json')
if __name__=='__main__':main()
