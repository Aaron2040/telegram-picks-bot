"""Segundo ensayo exploratorio. Selección solo con predicciones emitidas en meses previos."""
import numpy as np
from base_empates import *
def train():
    ms,g,n,p,rows,h=data()
    hist=league_history(ms)
    uehist=defaultdict(list)
    for c in ue.read(ue.OUT/'europa.json').values():
        for r in c['partidos']:
            if r['goles'] is not None:
                for side,t in enumerate(r['equipos']):uehist[national(t)].append((r['fecha'],r['goles'][side],r['goles'][1-side]))
    for t in uehist:uehist[t].sort()
    feats=np.array([features(m,v,r,hist,uehist) for m,v,r in zip(g,rows,h)])
    probs=np.array([m['probabilidad'] for m in rows])
    mu=np.array([v['estimacion'] for v in rows])[:,:,0]
    mat=mass(mu);idx=np.arange(len(g))
    top=np.argsort(-mat,axis=1,kind='stable')[:,:3]
    labs=np.array([m.score for m in g[:n]])
    code=labs[:,0]*24+labs[:,1]
    y=np.sign(labs[:,1]-labs[:,0]).astype(int)+1
    months=np.array([m.day[:7] if m.score is not None else 'futuro' for m in g])
    periods=sorted(set(months))
    # Cuatro estimadores de empate, todos reentrenados antes del mes.
    variants=[(8,240),(22,240),(32,240),(32,900)]
    calibrated={q:probs.copy() for q in variants}
    calibrated[(0,0)]=probs.copy()
    cand_z={}
    # Tres niveles de contracción de la corrección de frecuencia.
    for prior in (400,1200,3000):
        for lead in (0,.03,.06,.10):
            cand_z[prior,lead]=top.copy()
    for month in periods[1:]:
        tr=np.where(months[:n]<month)[0];ts=np.where(months==month)[0]
        for k,reg in variants:
            par=fitdraw(feats[tr,:k],(y[tr]==1)*1.,probs[tr,1],reg)
            calibrated[k,reg][ts]=draw_apply(feats[ts,:k],probs[ts],par)
        for prior in (400,1200,3000):
            wt=correct(mat,code,tr,prior)
            val=np.take_along_axis(mat[ts],top[ts],axis=1)*wt[groups()[top[ts]]]
            for lead in (0,.03,.06,.10):
                # Solo se cambia un 1-1 cuando otro de los tres lo adelanta con margen.
                diff=(val[:,1:].max(1)>val[:,0]*(1+lead))&(top[ts,0]==25)
                cand_z[prior,lead][ts[diff]]=np.take_along_axis(top[ts],np.argsort(-val,axis=1,kind='stable'),axis=1)[diff]
    cand_x={}
    for q,pr in calibrated.items():
        ratio=pr[:,1]/pr[:,[0,2]].max(1)
        for cut in (.65,.70,.75,.80):
            cand_x[q,cut]=np.where(ratio>=cut,1,probs.argmax(1))
    decision=probs.argmax(1);priority=top.copy();declared=probs.copy()
    config=[];b=probs.argmax(1)
    for month in periods[1:]:
        u=np.where(months[:n]<month)[0];ix=np.where(months==month)[0]
        def choose_x(k):
            choice=cand_x[k][u]
            hits=(choice==y[u]).sum()
            correct_draw=((choice==1)&(y[u]==1)).sum()
            # Premiamos el acierto general y damos 0,25 adicional a una X correcta.
            return hits+.25*correct_draw, hits, -int((choice==1).sum())
        def choose_score(k):
            t=cand_z[k][u,0]
            # Priorizar primer marcador e incentivar variedad solo al desempatar.
            return int((t==code[u]).sum()),-int((t==25).sum())
        sk=max(cand_z,key=choose_score) if len(u)>=400 else (1200,.03)
        xk=max(cand_x,key=choose_x) if len(u)>=400 else ((8,240),.75)
        decision[ix]=cand_x[xk][ix]
        declared[ix]=calibrated[xk[0]][ix]
        priority[ix]=cand_z[sk][ix]
        config.append(dict(corte=month,n=len(u),x=xk,marcador=sk))
    assert np.all(np.sort(priority,axis=1)==np.sort(top,axis=1))
    def evaluate(ix,decision,priority,declared):
        k=grade(y[ix],declared[ix],decision[ix])
        k.update(top1=int((priority[ix,0]==code[ix]).sum()),unos=int((priority[ix,0]==25).sum()),
            top3=int((priority[ix]==code[ix,None]).any(1).sum()))
        return k
    masks={'J2+':idx[:n],'antes de diciembre':idx[months<'2026-12'],'diciembre':idx[months=='2026-12']}
    league=np.array([m.league for m in g[:n]])
    masks.update({k:np.where(league==k)[0] for k in sorted(set(league))})
    scores={t:evaluate(ix,decision,priority,declared) for t,ix in masks.items()}
    for t in ('J2+','antes de diciembre','diciembre'):
        print(t,{k:v for k,v in scores[t].items() if k not in ('recall','matriz')})
    print(config)
    def scores_by(k,ix):
        p=cand_z[k][ix,0]
        return [int((p==code[ix]).sum()),int((p==25).sum())]
    rank=[dict(reg=k[0],margen=k[1],general=scores_by(k,masks['J2+']),anterior=scores_by(k,masks['antes de diciembre']),diciembre=scores_by(k,masks['diciembre'])) for k in cand_z]
    print('rango',[(z['reg'],z['margen'],z['general'],z['anterior']) for z in rank])
    draw=[]
    for key,pick in cand_x.items():
        a=[grade(y[t],calibrated[key[0]][t],pick[t]) for t in list(masks.values())[:3]]
        row=dict(modelo=key[0],minimo=key[1],general=a[0],anterior=a[1],diciembre=a[2])
        draw.append(row)
        print(key,*[[s['hits'],s['x_pick'],s['x_hit']] for s in a])
    ue.dump('selectiva.json',dict(config=config,resumen=scores,variantes=draw,orden=rank))
    ue.dump('selectiva_predicciones.json',[dict(id=m.panel['key'],equipos=[m.panel['local'],m.panel['visita']],fecha=m.day,liga=m.league,jornada=m.week,top3=[[int(t//24),int(t%24)] for t in priority[i]],probs=declared[i],decision=int(decision[i]),real=m.score) for i,m in enumerate(g)])
if __name__=='__main__':train()
