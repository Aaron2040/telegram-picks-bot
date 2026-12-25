"""Reevaluación por bloques anteriores al 5 de diciembre, entrenamiento y ajuste anidados."""
import actual as a
from entrenar import fit,apply,consistent
import numpy as np
import json
from pathlib import Path
from contraste import score_only,rank
def run():
    dates,X,Y,_,_=a.inputs()
    days=np.unique(dates[dates<'2026-12-05'])
    scores=[]
    for block in np.array_split(days[len(days)//2:],4):
        cut=block[0]
        tr=(dates<cut)
        va=np.isin(dates,block)
        grid,n,_=a.tune_scores(dates,X,Y,cut)
        assert max(dates[tr])<min(dates[va])
        mu=[]
        for group,pen in [('base',.35)]+grid:
            data=a.layout(X,group)
            gm=a.goal_fit(data[tr],Y[tr],group,pen)
            mu.append(apply(gm,data[va]))
        base=mu[0];revised=np.mean(mu[1:],axis=0)
        losses=[a.score_loss(m[:,:,0],Y[va,:,0]) for m in [base,revised]]
        hit=[]
        for idx,(old,new,y) in enumerate(zip(base,revised,Y[va])):
            seed=int(np.where(va)[0][idx])+1000
            ranks=[]
            for means,count in [(old,10000),(old,100000),(new,100000)]:
                sim=score_only(means,seed,count)
                ranks.append(rank(a.top_scores(sim),tuple(y[:,0])))
            hit.append(ranks)
        scores.extend(hit)
        print(cut,grid,len(hit),(np.array(hit)>0).sum(0),float((losses[1]-losses[0]).mean()))
    scores=np.array(scores)
    metrics={'n':len(scores),'top1':(scores==1).sum(0).tolist(),'top3':(scores>0).sum(0).tolist()}
    print(metrics)
    (a.OUT.parent/'validacion_top3_bloques.json').write_text(json.dumps(metrics))
if __name__=='__main__':run()
