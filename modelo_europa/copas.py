"""Ajuste prepartido de los conteos con partidos de otras competiciones de la temporada."""
from collections import defaultdict, Counter
from datetime import date
import json
import unicodedata
import numpy as np
from fuentes_recientes import ALIAS
from entrenar import simulate, result

CUPS={
    "UEFA_1_champions-league": "Champions League",
    "UEFA_1_europa-league": "Europa League",
    "UEFA_1_conference-league": "Conference League",
    "ENG_CUP_efl-cup": "Copa de la Liga inglesa",
    "ENG_CUP_fa-cup": "FA Cup",
    "ESP_CUP_copa-del-rey": "Copa del Rey",
    "FRA_CUP_coupe-de-france": "Copa de Francia",
    "GER_CUP_dfb-pokal": "Copa de Alemania",
    "ITA_CUP_coppa-italia": "Copa Italia",
    "NED_CUP_knvb-beker": "Copa de Países Bajos",
    "POR_CUP_taca-de-portugal": "Copa de Portugal"
}
FIELDS=['goals','shots','target','corners','fouls']
SCALE=np.array([1.4,12.,4.3,5.,12.])
EXTRA={
 'Atleti':'Atlético de Madrid','B. Dortmund':'Borussia Dortmund','Bayern München':'FC Bayern München',
 'Bayern Munich':'FC Bayern München','Leipzig':'RB Leipzig','Paris':'Paris Saint-Germain','Porto':'FC Porto',
 'Stuttgart':'VfB Stuttgart','Hoffenheim':'TSG Hoffenheim','Leverkusen':'Bayer 04 Leverkusen',
 'Union SG':'Union St.-Gilloise','Braga':'SC Braga','Copenhagen':'F.C. København','Freiburg':'SC Freiburg',
 'Midtjylland':'FC Midtjylland','Nordsjælland':'FC Nordsjælland','AFC Bournemouth':'Bournemouth',
 'Brighton & Hove Albion':'Brighton','Coventry City':'Coventry','Ipswich Town':'Ipswich',
 'Leeds United':'Leeds','Newcastle United':'Newcastle','Tottenham Hotspur':'Spurs',
 'Deportivo':'RC Deportivo','PSG':'Paris Saint-Germain','Brest':'Stade Brestois 29',
 'Troyes':'ESTAC Troyes','Augsburg':'FC Augsburg','FC Cologne':'1. FC Köln','Hamburg SV':'Hamburger SV',
 'Mainz':'1. FSV Mainz 05','Schalke 04':'FC Schalke 04','Ajax Amsterdam':'Ajax',
 'Feyenoord Rotterdam':'Feyenoord','G.A. Eagles':'Go Ahead Eagles','Vitoria Guimaraes':'Vitória SC',
}
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalnum())

def aliases(teams):
    names={norm(t):t for t in teams}
    for a,b in [p for local in ALIAS.values() for p in local.items()]+list(EXTRA.items()):
        if b in teams:names.setdefault(norm(a),b)
    return names

def read_cups(a,games):
    names=aliases({g[k] for g in games for k in ('local','visita')})
    domestic={f[:3]:{team for g in games if g['liga']==label for team in (g['local'],g['visita'])}
              for f,label in a.FOLDERS.items()}
    matches=defaultdict(list)
    for folder,label in CUPS.items():
        p=a.CACHE/(folder+'_results.csv')
        if not p.exists():continue
        for r in a.records(p.read_bytes()):
            day=r['date']
            if not f'{a.YEAR}-07-01'<=day<=str(a.TODAY):continue
            if not all(r.get('ft_'+s,'').isdigit() for s in ['home','away']):continue
            clubs=tuple(names.get(norm(r[s])) for s in ('home','away'))
            if not any(clubs):continue
            if not folder.startswith('UEFA'):
                clubs=tuple(c if c in domestic[folder[:3]] else None for c in clubs)
                if not any(clubs):continue
            pair=[]
            for side in ('home','away'):
                fields=[r.get('ft_'+side)]+[r.get(side+'_'+j) for j in FIELDS[1:]]
                pair.append([int(v) if v and v.isdigit() else np.nan for v in fields])
            # Una sola aparición por club y día. Si hay doble fuente preferir la ficha completa.
            matches[folder,day,clubs].append((np.array(pair,float),r['home'],r['away']))
    rows=defaultdict(list)
    count=Counter()
    conflicts=0
    for (folder,day,clubs),records in matches.items():
        if len({tuple(d[:,0]) for d,*_ in records})!=1:
            conflicts+=1
            continue
        v,h,b=max(records,key=lambda x:np.isfinite(x[0]).sum())
        for i,club in enumerate(clubs):
            if club:
                rows[club].append((day,folder,clubs[1-i] or (b,h)[i],v[[i,1-i]]))
        count[CUPS[folder]]+=1
    return {club:sorted(hist,key=lambda s:s[0]) for club,hist in rows.items()},dict(count),conflicts

def features(day,history):
    """Producción y concesiones por acción. La falta de una ficha nunca se interpreta como cero jugadas."""
    past=[m for m in history if m[0]<day]
    load=np.zeros(4)
    numer=np.zeros((2,5))
    denom=np.zeros_like(numer)
    for played,cup,_,stats in past:
        gap=(date.fromisoformat(day)-date.fromisoformat(played)).days
        uefa=cup.startswith('UEFA')
        w=np.exp2(-gap/36)*(1 if uefa else .55)
        load+=np.array([gap<=4,gap<=14,uefa,not uefa])*np.array([1,.5,w/4,w/3])
        valid=np.isfinite(stats)
        numer[valid]+=w*np.clip((stats/SCALE-1)[valid],-1,1.5)
        denom[valid]+=w
    extra=numer/(denom+2.5)
    # Ficha de la última copa del equipo y fechas que se pueden auditar.
    details={'n':len(past),'torneos':dict(Counter(CUPS[m[1]] for m in past))}
    if past:details.update(fecha=past[-1][0],rival=past[-1][2],copa=CUPS[past[-1][1]])
    return np.column_stack([np.tile(load,(5,1)),extra.T, np.tile(extra[:,:3].mean(axis=1),(5,1))]),details

def build_row(g,cups):
    day=g['fecha']
    pair=[features(day,cups.get(g[k],[])) for k in ('local','visita')]
    xx=np.array([v[0] for v in pair])
    return np.concatenate((xx,xx[::-1]),axis=-1),[p[1] for p in pair]

def fit_extra(xs,residuals,weights):
    # Ajuste regularizado de residuos respecto al pronóstico que solo conocía la liga.
    # Centrar al entrenar evita atribuir a las copas el sesgo medio de las ligas.
    coeff=[]
    for j in range(5):
        x=xs[:,j,:]
        x=x-np.average(x,axis=0,weights=weights)
        y=residuals[:,j]
        wt=x.T*weights
        beta=np.linalg.solve(wt@x+np.eye(x.shape[-1])*48,wt@y)
        coeff.append(beta)
    return np.array(coeff)

def train(games,cups):
    lab=sorted((g for g in games if not g.get('sinPrevia')),key=lambda g:g['fecha'])
    rows=[build_row(g,cups) for g in lab]
    done=[i for i,g in enumerate(lab) if g.get('real')]
    if not done:return
    x=np.array([rows[i][0] for i in done])
    ref=np.array([lab[i].get('estilo',lab[i])['estimacion'] for i in done])[:,:,:5]
    obs=np.array([lab[i]['real'] for i in done])[:,:,:5]
    residuals=np.clip((obs-ref)/SCALE,-2,2)
    dates=np.array([date.fromisoformat(lab[i]['fecha']).toordinal() for i in done])
    rounds=np.array([lab[i]['jornada'] for i in done])
    leagues=np.array([lab[i]['liga'] for i in done])
    models={}
    for g,(features_,meta) in zip(lab,rows):
        key=(g['fecha'],g['liga'],g['jornada'])
        if key not in models:
            now=date.fromisoformat(g['fecha']).toordinal()
            mask=(dates<now)&((leagues!=g['liga'])|(rounds<g['jornada']))
            n=int(mask.sum())
            coeff=fit_extra(x[mask].reshape(-1,5,16),residuals[mask].reshape(-1,5),
                            np.repeat(np.exp2((dates[mask]-now)/80),2)) if n>=80 else np.zeros((5,16))
            models[key]=(n,coeff)
        n,coeff=models[key]
        delta=np.einsum('ijk,jk->ij',features_,coeff)
        pred=np.array(g['estimacion'],float)
        pred[:,:5]=np.maximum(.1,pred[:,:5]+np.clip(delta,-.25,.25)*SCALE)
        pred[:,2]=np.maximum(pred[:,2],pred[:,0])
        pred[:,1]=np.maximum(pred[:,1],pred[:,2])
        pred[:,8]=np.clip(pred[:,8],0,pred[:,1]-pred[:,2])
        pred[:,9]=pred[::-1,2]-pred[::-1,0]
        yield g,pred,meta,n

def audit_counts(data):
    """Evaluación separada del entrenamiento. Mismos partidos, misma definición por modelo."""
    from entrenar import simulate_style
    from indicadores import rank_events,observed
    check=[g for g in data['games'] if g.get('real') and all(g.get(k) for k in ('base','estilo','duelo','copas'))]
    summary={}
    for profile in ('ajustado','copas','base','duelo','estilo'):
        first=hits=n=0
        for game in check:
            p=game if profile=='ajustado' else game[profile]
            seed=int(p['key'][1:])
            if profile=='estilo':
                sim=simulate_style(p['mezcla'],seed,data['size'])
            else:
                sim=simulate(np.array(p['estimacion']),seed,10000 if profile=='base' else data['size'])
            picks=rank_events(sim)
            for i,item in enumerate(picks):
                ok=observed(game['real'],item)==item['option']
                hits+=int(ok)
                first+=int(ok and i==0)
                n+=1
        summary[profile]=dict(n=len(check),cantidad=n,primero=first,aciertos=hits)
    return summary

def enrich(a,data):
    allgames=data['historial']+data['games']
    cups,count,conflicts=read_cups(a,allgames)
    if not count:return {}
    affected=0
    for g,pred,past,n in train(allgames,cups):
        seed=int(g['key'][1:])
        sim=simulate(pred,seed,data['size'],goals_only=True)
        picks=a.top_scores(sim,5)
        prob=np.bincount(result(sim[:,:,0]),minlength=3)/len(sim)
        latest=max([g['hasta']]+[x['fecha'] for x in past if x['n']])
        assert latest<g['fecha']
        g['copas']=dict(key='c'+g['key'][1:],estimacion=pred.tolist(),marcadores=picks[:3],alternativas=picks[3:],
                   probabilidad=prob.tolist(),externos=past,entrenamiento=n,hasta=latest)
        affected+=int(any(m['n'] for m in past))
    data['coberturaCopas']=dict(partidos=count,clubes=len(cups),conHistorial=affected,conflictos=conflicts)
    data['revisionCantidades']=audit_counts(data)
    return data['coberturaCopas']

if __name__=='__main__':
    import actual as a
    data=json.loads(a.OUT.read_bytes())
    print(enrich(a,data),flush=True)
    f=a.OUT.with_name('copas_'+a.SEASON+'.json')
    f.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
