"""Contraste reproducible sobre los mismos encuentros, sin entrenar en los objetivos."""
import json,sys,math
import numpy as np
import actual as a
from entrenar import simulate
from pathlib import Path
root=Path(__file__).resolve().parent/'salida'
def rank(rows,real):
    return next((i+1 for i,s in enumerate(rows) if (s['local'],s['visita'])==real),0)
def score_only(pred,seed,n):
    return simulate(pred,seed,n,goals_only=True)
if __name__=='__main__':
    ref=json.loads((root/'referencia_top3_20261221.json').read_bytes())
    old={a.matchkey(g):g for g in ref['games'] if g['real'] is not None}
    a.REPORT_KEYS=set(old)
    days,X,Y,queries,total=a.inputs()
    before=min(k[1] for k in old)
    grid,nval,report=a.tune_scores(days,X,Y,before)
    test=[v for v in queries if a.matchkey(v[1]) in old]
    assert len(test)==len(old)==89 and before=='2026-12-05'
    cases=[]
    for g,pred,seed,trained in a.predict(days,X,Y,test,grid):
        orig=old[a.matchkey(g)]
        assert [v[:7] for v in g['real']]==orig['real']
        real=tuple(v[0] for v in g['real'])
        oldp=np.array(orig['estimacion'])
        prev=score_only(oldp,int(orig['key'][1:]),100000)
        updated=score_only(pred,seed,100000)
        initial=rank(orig['marcadores'],real)
        same=rank(a.top_scores(prev),real)
        final=rank(a.top_scores(updated),real)
        cases.append(dict(liga=g['liga'],fecha=g['fecha'],local=g['local'],visita=g['visita'],real=real,
                          base=initial,base100k=same,nuevo=final,
                          anterior=orig['marcadores'],top=a.top_scores(updated),corte=trained))
    assert sum(bool(c['base']) for c in cases)==29
    def metrics(col):
        ranks=[r[col] for r in cases]
        return dict(top1=ranks.count(1),top3=len(ranks)-ranks.count(0))
    overall={k:metrics(k) for k in ('base','base100k','nuevo')}
    gains=sum(not r['base'] and bool(r['nuevo']) for r in cases)
    lost=sum(bool(r['base']) and not r['nuevo'] for r in cases)
    discordant=gains+lost
    pv=min(1,2*sum(math.comb(discordant,i) for i in range(min(gains,lost)+1))/2**discordant)
    print('Grupos',grid,nval, 'comparaciones',overall,'ganados',gains,'perdidos',lost,'p',round(pv,4))
    out=dict(modelos=grid,fecha_limite=before,validacion=nval,variantes=report,efectivos=overall,ganados=gains,perdidos=lost,p_mcnemar=pv,casos=cases)
    (root/'evaluacion_top3_89.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
