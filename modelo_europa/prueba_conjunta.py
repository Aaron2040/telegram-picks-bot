"""Prueba aislada por fecha del top tres. No sustituye los perfiles del panel."""
from pathlib import Path
import json,csv
import numpy as np
import actual as a
from entrenar import simulate,simulate_style

ROOT=a.OUT.parent/('comparativa_'+a.SEASON)
NAMES=['Original','Ajustado','Estilo y once','Promedio','Combinación entrenada']
SIZES=(10000,100000,500000,1000000)
W=30
H,A=np.divmod(np.arange(W**2),W)
SIGN=np.where(H>A,0,np.where(H==A,1,2))

def sample(g,n,offset):
    seed=int(g['key'][1:])+offset
    if 'mezcla' in g:
        x=simulate_style(g['mezcla'],seed,n,goals_only=True)
    else:
        x=simulate(np.array(g['estimacion']),seed,n,goals_only=True)
    if x.max()>=W:raise ValueError('Marcador fuera de matriz')
    return np.bincount(x[:,0,0]*W+x[:,1,0],minlength=W**2)

def distributions(game):
    # Muestras anidadas predefinidas, sin buscar una semilla que produzca un acierto.
    initial=10000 if game['key'][0]=='b' else 100000
    counts=sample(game,initial,0)
    assert [(int(i//W),int(i%W)) for i in np.argsort(-counts,kind='stable')[:3]]==[(m['local'],m['visita']) for m in game['marcadores']]
    out=[]
    for n in SIZES:
        if n<initial:estimate=sample(game,n,0)
        else:
            while counts.sum()<n:
                used=int(counts.sum())
                counts+=sample(game,min(100000,n-used),used+5000003)
            estimate=counts
        out.append(estimate/n)
    return np.array(out)

def weigh(history):
    # Ponderación agregada por aciertos del top 3 y precisión probabilística.
    if not history:return np.ones(3)/3
    score=np.sum([r['credit'] for r in history],axis=0)
    logits=.23*(score-score.max())
    w=np.exp(logits)
    return .8*w/w.sum()+.2/3

def score(items):
    past=[]
    for g,p in items:
        day=g['fecha']
        history=[r for r in past if r['day']<day and (r['league']!=g['liga'] or r['week']<g['jornada'])]
        w=weigh(history)
        pr=np.vstack([p,p.mean(axis=0),w@p])
        top=np.argsort(-pr,kind='stable')[:,:3]
        one=np.array([pr[:,SIGN==i].sum(axis=1) for i in range(3)]).T.argmax(1)
        # Puntuar solo una vez elegidas las tres opciones.
        truth=g['real'][0][0]*W+g['real'][1][0]
        hit=np.any(top==truth,axis=1)
        credit=hit[:3]+.35*np.log(p[:,truth].clip(1e-7))
        past.append(dict(day=day,league=g['liga'],local=g['local'],away=g['visita'],week=g['jornada'],
            before=max((r['day'] for r in history),default=''),count=len(history),w=w,
            top=top,truth=truth,p1=top[:,0]==truth,p3=hit,signo=one==SIGN[truth],credit=credit))
    return past

def main():
    data=json.loads(a.OUT.read_bytes())
    games=sorted([g for g in data['games'] if g.get('real') and g.get('base') and g.get('estilo')],key=a.matchkey)
    games.sort(key=lambda g:g['fecha'])
    if not games:raise ValueError('Sin fechas de comparación')
    ROOT.mkdir(exist_ok=True,parents=True)
    matrices=[]
    for i,g in enumerate(games,1):
        matrices.append(np.stack([distributions(m) for m in (g['base'],g,g['estilo'])],axis=1))
        if i%15==0:print(i,'de',len(games),flush=True)
    summary={}
    labels=lambda top:' / '.join(f'{j//W}–{j%W}' for j in top)
    with (ROOT/'prueba.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Escenarios','Fecha','Liga','Jornada','Local','Visita','Último ajuste','Ejemplos previos','Perfil','Top 3','Real','Acierto principal','Acierto top 3','Acierto 1X2','Pesos entrenados'])
        for z,n in enumerate(SIZES):
            runs=score([(g,m[z]) for g,m in zip(games,matrices)])
            for r in runs:
                assert r['before']<r['day']
                for i,name in enumerate(NAMES):
                    writer.writerow([n,r['day'],r['league'],r['week'],r['local'],r['away'],r['before'],r['count'],name,labels(r['top'][i]),labels([r['truth']]),int(r['p1'][i]),int(r['p3'][i]),int(r['signo'][i]),' / '.join('%.3f'%w for w in r['w']) if i==4 else ''])
            summary[n]={k:np.array([r[k] for r in runs]).sum(0).tolist() for k in ('p1','p3','signo')}
            print(n,summary[n],flush=True)
    (ROOT/'resultados.json').write_text(json.dumps(dict(n=len(games),orden=NAMES,prueba=summary),ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':main()
