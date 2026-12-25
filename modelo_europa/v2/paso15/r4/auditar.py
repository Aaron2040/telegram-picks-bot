"""Reconstrucción de la historia. La decisión de campo se mantiene aparte de los totales oficiales."""
from collections import Counter
import re
from .fuente import read,CACHE,actual,require,r,HERE
from .tarjetas import CARDS
from ..r2 import entrenar as common

OUT=HERE/'cobertura'


def clock(s):
    m=re.fullmatch(r"([0-9]+)'(?:[+]([0-9]+)')?",s)
    require(m is not None,'Reloj sin minuto')
    base,added=int(m[1]),int(m[2] or 0)
    require(1<=base<=90 and (not added or base in (45,90)),'No son 90 minutos')
    return base,added


def dismissal(info,player,team,tick):
    p=info['jugadores'].get(player)
    require(p and p['equipo']==team and p['rojas']==1,'Sin jugador sancionado comprobable')
    events=[x for x in info['eventos'] if player in x['ids'] and x['equipo']==team]
    red=[x for x in events if 'Red Card' in x['tipo'] and x['reloj']==tick]
    require(len(red)==1,'Revisar minuto o titular de la roja')
    if not (p['titular'] or p['entra']):return 'suplente sin participación'
    subs=[x for x in events if 'Substitution' in x['tipo']]
    if p['entra']:
        require(any(x['ids'][0]==player for x in subs),'Falta sustitución de entrada')
        if not any(x['orden']<red[0]['orden'] and x['ids'][0]==player for x in subs):
            return 'antes de entrar'
    if p['sale']:
        require(any(player in x['ids'][1:] for x in subs),'Falta sustitución de salida')
        if any(x['orden']<red[0]['orden'] and player in x['ids'][1:] for x in subs):
            return 'ya sustituido'
    return 'campo'


def fixture(rec,g,game,ht,detail):
    require(rec['equipos']==g['equipos'] and rec['fecha']==g['fecha'][:10] and rec['evento']==g['id'],'Identidad')
    require(g['marcador']==[int(x[0]) for x in game['real']],'Resultado distinto')
    goals=[0,0];reds=[0,0];field=[0,0];half=[0,0]
    timeline=[];discarded=[];raw=[]
    for seq,kind,team,tick,isgoal,isred,players in g['eventos']:
        if not (isgoal or isred):continue
        require(team in rec['equipos'] and isgoal!=isred,'Conflicto en tipo de acción')
        i=rec['equipos'].index(team)
        minute,added=clock(tick)
        raw.append((minute,added))
        if isgoal:
            goals[i]+=1
            half[i]+=int(minute<=45)
        elif not players:
            discarded.append((i,tick,'sin jugador, excede el total de la ficha'))
            continue
        else:
            redid=players[0]
            require(len(players)==1 and detail and detail['id']==rec['evento'],'Expulsión sin acta')
            reds[i]+=1
            status=dismissal(detail,redid,team,tick)
            if status!='campo':
                discarded.append((i,tick,status))
                continue
            field[i]+=1
        timeline.append((minute,added,seq,int(isred),i))
    require(raw==sorted(raw),'Orden de minutos contradictorio')
    require(goals==g['marcador'],'Cronología y goles distintos')
    require(reds==[int(x[6]) for x in game['real']],'Roja incompatible')
    if ht is not None:require(half==ht,'Descanso incompatible')
    for before,after in zip(timeline,timeline[1:]):
        if before[:2]!=after[:2]:continue
        require(detail is not None,'No se resuelve el orden de dos acciones')
        minute,added=before[:2]
        seconds=[]
        for t in (before,after):
            source=[e for e in detail['eventos'] if clock(e['reloj'])==(minute,added)
                    and e['equipo']==g['equipos'][t[4]] and int('Red Card' in e['tipo'])==t[3]]
            require(len(source)==1,'Evento duplicado')
            seconds.append(source[0]['segundos'])
        require(seconds[0]<seconds[1],'Orden intraminuto desconocido')
    return timeline,discarded,goals,reds,field


def collect():
    matches=read(CACHE/'identidades.json')
    games={r.gid(g):g for g in r.source()[0] if g.get('real') and g['jornada']>=2}
    require(len(games)==len(matches)==1320,'Muestra')
    data={}
    for file in sorted(CACHE.glob('*_*.json')):
        doc=read(file)
        for mid,match in doc['partidos'].items():
            require(mid not in data,'Evento repetido')
            data[mid]=(match,doc['url'],doc['captura'])
    history={(lg,*actual.identity(f,x)):x for f,lg in actual.FOLDERS.items() for x in actual.read(f,'results')}
    events={};problems=[];rows=[];excluded=[]
    for mid,rec in matches.items():
        gid=rec['id']
        raw=history.get((rec['liga'],rec['fecha'],rec['local'],rec['visita']),{})
        ht=[int(raw['ht_'+s]) for s in ('home','away')] if raw.get('ht_home') and raw.get('ht_away') else None
        file=CARDS/(mid+'.json')
        try:
            g,url,utc=data[mid]
            detail=read(file) if file.exists() else None
            ev,ex,goals,reds,field=fixture(rec,g,games[gid],ht,detail)
        except (KeyError,TypeError,ValueError) as err:
            problems.append((mid,str(err)))
            continue
        events[gid]=ev
        identity={k:rec[k] for k in ('liga','fecha','jornada','local','visita','evento')}
        excluded.extend(dict(**identity,lado=('local','visita')[i],reloj=t,causa=cause) for i,t,cause in ex)
        rows.append(dict(**identity,goles=sum(goals),expulsiones_ficha=sum(reds),expulsiones_campo=sum(field),
                         excluidas=len(ex),descanso_verificado=int(ht is not None),fuente=url,captura=utc,
                         acta_tarjetas=detail['url'] if detail else ''))
    return events,rows,excluded,problems


def main():
    events,rows,excluded,problems=collect()
    print('Verificados',len(rows),'pendientes',len(problems),Counter(x[1] for x in problems),problems[:6])
    print('Exclusiones',Counter(x['causa'] for x in excluded))
    if problems:return
    require(len(events)==1320,'Corte incompleto')
    OUT.mkdir(exist_ok=False)
    common.table(OUT/'partidos.csv',rows)
    common.table(OUT/'exclusiones.csv',excluded)
    common.serial(CACHE/'cronologia.json',events)
    print('Totales', {k:sum(x[k] for x in rows) for k in ('goles','expulsiones_ficha','expulsiones_campo','descanso_verificado')})


if __name__=='__main__':main()
