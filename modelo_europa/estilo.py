"""Contraste por jornada con dos onces plausibles por club. Solo datos locales de la temporada."""
from collections import defaultdict, Counter
import csv, json, hashlib
import numpy as np
import actual as a
import jornadas as j
from contexto import Context, age
from frecuencias import estimate
from entrenar import simulate_style, result

FOLDER=a.OUT.parent/('estilo_'+a.SEASON)
FEATURES=('posesion','pase','ritmo','centros','defensas','puntas','xG','xGA',
          'bajas','continuidad','descanso','transiciones','precision_tiro',
          'tiros_XI','arco_XI','faltas_XI','goles_XI','cambios_XI')
PERFORMANCE=('shots','sot','fouls_committed','goals')
REFERENCE=np.array([1.2,.4,1.2,.135])
def role(pos):
    return next((i for i,choices in enumerate([('G',),('CD','LB','RB','SW'),('LM','RM','CM','DM','AM'),('LF','RF','CF','F')])
                 if pos.split('-')[0] in choices),4)

def players(folder):
    table=defaultdict(dict)
    for r in a.read(folder,'players'):
        if r.get('player_id') and r.get('side') in ('H','A'):
            k=a.identity(folder,r)
            table[k,r['side']][r['player_id']]=r
    return table

def player_input(acts,days):
    """No se recibe el acta del partido objetivo. Minutos como suplente sí informan la tasa."""
    starts=Counter()
    minutes=Counter()
    recent=Counter()
    names={}
    roles={}
    production=defaultdict(lambda:np.zeros(4))
    lineups=[]
    for i,sheet in enumerate(acts):
        xi=set()
        for pid,p in sheet.items():
            # Las actas complementarias sin minutos solo sirven para reconocer a los titulares.
            mins=float(p.get('minutes') or 0)
            names[pid]=p['name']
            if mins>0 and all(p.get(k) not in (None,'') for k in PERFORMANCE):
                minutes[pid]+=mins
                production[pid]+=np.array([float(p[k]) for k in PERFORMANCE])
            if p['starter']=='1':
                xi.add(pid)
                roles[pid]=role(p['position'])
            if i>=len(acts)-5:
                weight=.8**(len(acts)-i-1)
                recent[pid]+=weight*mins
                if p['starter']=='1':starts[pid]+=weight
        if len(xi)==11:lineups.append(xi)
    order=sorted(starts,key=lambda p:(-starts[p],-recent[p],p))
    gk=[p for p in order if roles[p]==0]
    usual=(gk[:1]+[p for p in order if roles[p]!=0])[:11]
    # Asignar las rotaciones a jugadores de la misma línea con minutos recientes.
    # No atribuir un puesto a suplentes que solo figuren como SUB.
    alt=list(usual)
    replacements=[]
    for p in sorted(recent,key=lambda p:(-recent[p],p)):
        if p in usual or recent[p]<=0 or roles.get(p,4) not in (1,2,3):continue
        out=next((q for q in reversed(usual) if roles[q]==roles[p] and q in alt),None)
        if out is None:continue
        replacements.append([names[out],names[p]])
        alt[alt.index(out)]=p
        if len(replacements)>=3:break
    previous=lineups[-8:]
    changes=[11-len(u&v) for u,v in zip(previous,previous[1:])]
    chance=(sum(c>=3 for c in changes)+1)/(len(changes)+3)
    if days<=4:chance+=.1
    chance=round(min(.8,chance),4) if replacements and len(usual)==11 else 0.
    # Tres partidos de regularización por jugador. Usar solo la producción conocida al corte.
    rates={p:(production[p]+3*REFERENCE)/(minutes[p]/90+3) for p in production}
    def impact(ids):
        if len(ids)!=11 or len(usual)!=11:return np.zeros(5)
        values=sum((rates.get(p,REFERENCE) for p in sorted(ids)),np.zeros(4))
        return np.r_[(values-11*REFERENCE)/[3,1.6,3,.8], (11-len(set(ids)&lineups[-1])-2)/2 if lineups else 0.]
    info=dict(usual=[names[p] for p in usual],cambios=replacements,rotacion=chance)
    return impact(usual),impact(alt),impact,info

def team(team_name,day,history,ctx,acts):
    past=[(m,'H' if m.home==team_name else 'A') for m in history if team_name in m.key[1:]]
    if not past:
        return np.zeros((2,len(FEATURES))),dict(rotacion=0,cambios=[],usual=[],previos=0),lambda ids:np.zeros(5)
    ctx.teams[team_name]=[ctx.past[m.key,side] for m,side in past]
    x,info=ctx.before(team_name,day)
    rest=age(day,past[-1][0].day)
    typical,rotated,impact,summary=player_input([acts[m.key,s] for m,s in past],rest)
    info.update(summary,previos=len(past))
    stats=np.array([m.values[int(s=='A')] for m,s in past[-5:]])
    acc=(stats[:,2].sum()+3.3)/(stats[:,1].sum()+10)
    fixed=np.array([(x[12]-50)/10,(x[11]-80)/10,(x[9]-3)/1.5,(x[10]-4)/2,x[7]-4,x[8]-1,
                    x[0],x[1],x[3]/4,(x[5]-8)/2,(min(9,rest)-6)/3,(x[9]-3)*(50-x[12])/20,(acc-.33)/.1])
    return np.stack([np.r_[fixed,v] for v in (typical,rotated)]).clip(-2.5,2.5),info,impact

def pairs(v):
    return np.concatenate([v,v[...,::-1,:]],axis=-1)

def make_row(g,r,history,ctx,acts):
    squads=[team(t,g.day,history,ctx,acts) for t in g.key[1:]]
    # Matriz de cuatro escenarios prepartido, ninguna columna usa la alineación observada.
    variations=np.array([[squads[0][0][i],squads[1][0][k]] for i,k in ((0,0),(0,1),(1,0),(1,1))])
    profiles=[s[1] for s in squads]
    p,q=[t['rotacion'] for t in profiles]
    weights=np.array([(1-p)*(1-q),(1-p)*q,p*(1-q),p*q])
    return dict(game=g,record=r,contexts=profiles,X=pairs(variations),w=weights,
                rate=np.array(r['equilibrado']['medias']),impact=[s[2] for s in squads])

def learn_example(row,acts):
    # Se registra después de pronosticar. Estos campos solo se usan en jornadas posteriores.
    game=row['game']
    x=row['X'][0,:,:len(FEATURES)].copy()
    for i,s in enumerate('HA'):
        xi=[pid for pid,p in acts[game.key,s].items() if p['starter']=='1']
        if len(xi)==11:x[i,-5:]=row['impact'][i](xi).clip(-2.5,2.5)
    row['training']=pairs(x)

def rates(row,previous):
    # Regresión de corrección sobre la media de Poisson. Contraer señales débiles al inicio.
    base=row['rate']
    offsets=np.zeros((2*len(FEATURES),len(j.STATS)))
    strength=np.full(len(j.STATS),.45)
    if previous:
        x=np.vstack([r['training'] for r in previous])
        target=np.vstack([r['game'].values for r in previous])
        baseline=np.vstack([r['rate'] for r in previous])
        center=np.maximum(.1,baseline.mean(0))
        offsets=np.linalg.solve(x.T@x+np.eye(x.shape[1])*160,x.T@((target-baseline)/center))
        old=np.sum([r['loss'] for r in previous],0)
        strength=np.array([.15,.55,1.])[np.argmin(old+np.array([[.10],[0.],[.15]]),axis=0)]
    # En el arranque, contracción pronunciada hacia el promedio del equipo.
    correction=(row['X']@offsets).clip(-.4,.4)
    contribution=row['X'][:,:,13:17]
    correction[:,:,:3]+=.065*contribution[:,:,[3,0,1]]
    correction[:,:,4]+=.06*contribution[:,:,2]
    pool=j.adjust(base[None,None]*np.exp(correction[None]*np.array([.15,.55,1.])[:,None,None,None]),1.)
    rates=j.adjust(base*np.exp(correction*strength),1.)
    if row['game'].values is not None:
        row['loss']=j.error_grid(np.einsum('k,mkij->mij',row['w'],pool),row['game'].values)
    return rates,offsets,strength

def mixture(row,variants):
    return [dict(peso=float(w),tasas=r.round(7).tolist(),rotados=[bool(i//2),bool(i%2)])
            for i,(w,r) in enumerate(zip(row['w'],variants)) if w>0]

def assess(sim,mean,actual):
    scores=a.top_scores(sim,8)
    guesses=[(s['local'],s['visita']) for s in scores]
    truth=tuple(actual[:,0])
    rank=guesses.index(truth)+1 if truth in guesses else 0
    probs=np.bincount(result(sim[:,:,0]),minlength=3)/len(sim)
    hits=np.floor(mean+.5)==actual
    return dict(puesto=rank,marcadores=guesses,signo=int(probs.argmax()),real=int(result(actual[:,0])),
                exactos=hits.astype(int).tolist(),error=np.abs(actual-mean).tolist(),
                previsto=mean.round(4).tolist())

def evaluate(rows,name):
    items=[r[name] for r in rows]
    ranks=np.array([m['puesto'] for m in items])
    hits=np.array([m['exactos'] for m in items])
    errors=np.array([m['error'] for m in items])
    clean=dict(n=len(rows),top1=int((ranks==1).sum()),top3=int(((ranks>0)&(ranks<=3)).sum()),
               top8=int((ranks>0).sum()),signo=sum(m['signo']==m['real'] for m in items),
               empates=sum(m['signo']==1 for m in items),uno_uno=sum(m['marcadores'][0]==(1,1) for m in items),
               aciertos=hits.sum((0,1)).tolist(),mae=errors.mean((0,1)).round(4).tolist())
    return clean

def report(rows,models,dest):
    dest.mkdir(exist_ok=True,parents=True)
    for path,data in [('parametros.json',models),('pronosticos.json',rows)]:
        (dest/path).write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
    with (dest/'comparacion.csv').open('w',newline='',encoding='utf-8-sig') as file:
        writer=csv.writer(file,delimiter=';')
        writer.writerow(['Liga','Jornada','Fecha','Local','Visitante','Último partido usado','Partidos previos de liga','Previos local','Previos visitante','Resultado','Perfil','Puesto exacto (0 fuera)','1X2','Ocho marcadores']+[s+' local / visita' for s in j.STATS])
        for r in rows:
            for name in ('base','estilo'):
                m=r[name]
                writer.writerow([r['liga'],r['jornada'],r['fecha'],r['local'],r['visita'],r['hasta'],r['partidos'],*r['previos'],
                  '%d–%d'%(r['real'][0][0],r['real'][1][0]),name,m['puesto'],'1X2'[m['signo']],
                  ', '.join('%d–%d'%v for v in m['marcadores'])]+['%d / %d'%(int(x+.5),int(y+.5)) for x,y in zip(*m['previsto'])])
    summaries={}
    for code,group in [('J2–16',[r for r in rows if r['jornada']<=16]),('Total',rows)]+[(l,[r for r in rows if r['liga']==l]) for l in a.FOLDERS.values()]:
        if group:summaries[code]={name:evaluate(group,name) for name in ('base','estilo')}
    with (dest/'estadisticas.csv').open('w',newline='',encoding='utf-8-sig') as file:
        writer=csv.writer(file,delimiter=';')
        writer.writerow(['Jornadas','Estimación','Acción','Equipos-partido','Aciertos exactos','Porcentaje','Error absoluto medio al entero'])
        for label,group in [('2–16',[r for r in rows if r['jornada']<=16]),('Todas',rows)]:
            if not group:continue
            real=np.array([r['real'] for r in group])
            for name,mode in [('Equilibrado','base'),('Estilo y once','estilo'),('Estilo y frecuencia','frecuentes')]:
                fore=np.array([r[mode] if mode=='frecuentes' else r[mode]['previsto'] for r in group])
                err=abs(np.floor(fore+.5)-real)
                hits=(err==0).sum((0,1))
                for i,stat in enumerate(j.STATS):
                    writer.writerow([label,name,stat,len(group)*2,int(hits[i]),round(50*hits[i]/len(group),3),round(err[:,:,i].mean(),4)])
    (dest/'metricas.json').write_text(json.dumps(dict(stats=j.STATS,resultados=summaries),ensure_ascii=False,indent=2),encoding='utf8')
    print(summaries.get('J2–16'),flush=True)

def enrich(out,backtest=False,n=100000,dest=FOLDER,archive=False):
    if archive:out['historial']=[]
    panel={a.matchkey(g):g for g in out['games']}
    rows=[]
    models={}
    for folder,league in a.FOLDERS.items():
        fixtures,future,last,versions=j.inputs(folder,True)
        future=[m for m in future if (league,*m.key) in panel]
        games={m.key:m for m in fixtures+future}
        context=Context(folder,a.CACHE/'contexto.json',a.read(folder,'players'),a.identity)
        context.past={}
        acts=players(folder)
        for m in fixtures:
            context.add(m.key,m.row)
            for side,t in zip('HA',m.key[1:]):context.past[m.key,side]=context.teams[t][-1]
        learned={}
        if archive:
            # Conservar incluso las jornadas adelantadas, siempre con el corte de fecha real.
            last=max((g.week for g in fixtures),default=last)
            roster=a.roster(folder)
            missing={g.key:g for g in fixtures if (league,*g.key) not in panel}
        for rec in j.walk(fixtures,future,last,versions,n=0):
            key=(rec['fecha'],rec['local'],rec['visita'])
            g=games[key]
            history=j.previous(fixtures,g.week,rec['limite'])
            prior=[learned[m.key] for m in history if m.key in learned]
            row=make_row(g,rec,history,context,acts)
            variants,coef,strength=rates(row,prior)
            mix=mixture(row,variants)
            mean=sum(p['peso']*np.array(p['tasas']) for p in mix)
            row['mean']=mean.round(4)
            if archive or backtest or (league,*key) in panel:
                counts=estimate(row['mean'],np.array([r['mean'] for r in prior]).reshape(-1,10),
                                np.array([r['game'].values for r in prior]).reshape(-1,10))
            seed=int.from_bytes(hashlib.sha256('|'.join(key).encode()).digest()[:5],'big')
            entry=panel.get((league,*key))
            archived=archive and key in missing
            if entry is not None or archived or backtest and g.values is not None:
                sim=simulate_style(mix,seed,n,goals_only=entry is None)
            if entry is not None or archived:
                info=a.summarize(sim,mean,seed,rec['ultima_fecha'],'s')
                info.update(mezcla=mix,frecuentes=counts.tolist(),contexto=row['contexts'],jornada=g.week,hasta=rec['ultima_fecha'],
                            partidos=rec['partidos'],ajustes=len(prior))
                if archived:
                    # Calcular intervalos de estadísticas completas solo al abrir un partido del archivo.
                    info.pop('intervalo')
                    people=[]
                    for name in key[1:]:
                        past=[roster[m.key,name] for m in history if name in m.key[1:]]
                        people.extend(p[:3] for p in a.players(past,roster[key,name],name))
                    out['historial'].append(dict(**info,liga=league,fecha=g.day,local=g.home,visita=g.away,
                        real=rec['real'],full=bool(people),players=people,historico=True))
                    del missing[key]
                else:
                    entry['estilo']=info
                    if archive:entry['jornada']=g.week
                if backtest:
                    models[league+'/'+str(g.week)+'/'+rec['limite']]=dict(variables=FEATURES,coef=coef.round(9).tolist(),
                              escala=strength.tolist(),parametros=rec['equilibrado']['params'],previos=len(prior))
            if g.values is not None:
                if backtest:
                    baseline=a.simulate(row['rate'],int.from_bytes(hashlib.sha256('|'.join(key).encode()).digest()[:4],'big'),n,goals_only=True)
                    rows.append(dict(liga=league,jornada=g.week,fecha=g.day,local=g.home,visita=g.away,
                       hasta=rec['ultima_fecha'],partidos=rec['partidos'],previos=[c['previos'] for c in row['contexts']],
                       real=rec['real'],frecuentes=counts.tolist(),base=assess(baseline,row['rate'],g.values),estilo=assess(sim,mean,g.values)))
                learn_example(row,acts)
                learned[key]=row
        if archive:
            for key,g in missing.items():
                # Sin partidos anteriores en la misma temporada, solo hay estadísticas observadas.
                ident=int.from_bytes(hashlib.sha256('|'.join((league,*key)).encode()).digest()[:5],'big')
                out['historial'].append(dict(key='r'+str(ident),liga=league,fecha=g.day,local=g.home,visita=g.away,
                    jornada=g.week,real=g.values.astype(int).tolist(),historico=True,sinPrevia=True,full=False))
        print(league,len(learned),'evaluados',flush=True)
    if backtest:report(rows,models,dest)

def freeze(out,folder=FOLDER):
    """Guardar una primera versión antes del día del encuentro. Nunca reescribir esa versión."""
    folder.mkdir(exist_ok=True,parents=True)
    file=folder/'previas.json'
    saved=json.loads(file.read_bytes()) if file.exists() else {}
    day=str(a.TODAY)
    for g in out['games']:
        v=g.get('estilo')
        if not v:continue
        key='|'.join(a.matchkey(g))
        if g['real'] is None and day<g['fecha'] and out['updated']==day:
            saved.setdefault(key,dict(fecha=day,top=v['marcadores'],otros=v['alternativas'],
               medias=v['estimacion'],frecuentes=v['frecuentes'],probabilidad=v['probabilidad'],size=out['size']))
        if g['real'] is not None and key in saved and saved[key]['fecha']<g['fecha']:
            v['previaEstilo']=saved[key]
    temp=file.with_suffix('.tmp')
    temp.write_text(json.dumps(saved,ensure_ascii=False,allow_nan=False),encoding='utf8')
    temp.replace(file)
    return len(saved)

def stage():
    """Actualizar localmente una copia del panel. Nunca alterar las previas publicadas."""
    out=json.loads(a.OUT.read_bytes())
    for g in out['games']:
        for m,n in [(g,out['size']),(g['base'],10000)]:
            sim=a.simulate(np.array(m['estimacion']),int(m['key'][1:]),n,goals_only=True)
            scores=a.top_scores(sim,8)
            assert m['marcadores']==scores[:3],m['key']
            m['alternativas']=scores[3:]
    enrich(out,True,out['size'])
    assert all('estilo' in g for g in out['games'])
    (FOLDER/a.OUT.name).write_text(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')

if __name__=='__main__':stage()
