"""Convierte partidos y eventos Wyscout a tablas partido/equipo y jugador."""
from collections import defaultdict, Counter
import json, zipfile, csv, gc
if __package__:
    from .descargar import DATA, ROOT, download
else:
    from descargar import DATA, ROOT, download

LIGAS={'England':'Premier League','Spain':'LaLiga','Italy':'Serie A','Germany':'Bundesliga','France':'Ligue 1'}
MET=['goles','remates','al_arco','corners','faltas','amarillas','expulsiones']
ESTILO=['pases','pases_buenos','centros','pases_largos','tercio_final','intercepciones','duelos','cabeza','contra','tiros_area','balon_parado']
PLAYER=['remates','al_arco','faltas','amarillas','barridas','recibidas_aprox']
OUT=ROOT/'salida'
def clean(s):
    if chr(92)+'u' in s and s.isascii():
        return s.encode().decode('unicode_escape')
    return s
def table(file,rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';')
        w.writeheader()
        w.writerows(rows)
def prepare():
    download()
    names={r['wyId']:clean(r['name']) for r in json.loads((DATA/'teams.json').read_bytes())}
    players={r['wyId']:clean(r['shortName']) for r in json.loads((DATA/'players.json').read_bytes())}
    matches=[]; playerrows=[]; games=0
    with zipfile.ZipFile(DATA/'matches.zip') as mz, zipfile.ZipFile(DATA/'events.zip') as ez:
        for key,league in LIGAS.items():
            ms=json.loads(mz.read('matches_'+key+'.json'))
            goals={}; teams={}; individuals=defaultdict(Counter); prev={}; counts=Counter()
            for m in ms:
                for d in m['teamsData'].values():
                    k=(m['wyId'],d['teamId'])
                    teams[k]=Counter()
                    goals[k]=d['score']
            # Cada país se libera antes de decodificar el siguiente.
            evs=json.loads(ez.read('events_'+key+'.json'))
            for ev in evs:
                mid,tid,pid=ev['matchId'],ev['teamId'],ev['playerId']
                if ev['matchPeriod'] not in ('1H','2H'): continue
                s=teams[mid,tid]; counts[mid]+=1
                p=individuals[mid,tid,pid]
                e,sub=ev['eventId'],ev.get('subEventId')
                tags={t['id'] for t in ev['tags']}
                origin=ev['positions'][0] if ev.get('positions') else {}
                if e==10 or sub in (33,35):
                    s['remates']+=1; p['remates']+=1
                    if (1801 in tags or 101 in tags) and 2101 not in tags:
                        s['al_arco']+=1; p['al_arco']+=1
                    s['cabeza']+=int(403 in tags)
                    s['tiros_area']+=int(origin.get('x',0)>=84 and 21<=origin.get('y',0)<=79)
                    s['balon_parado']+=int(sub in (33,35))
                if sub==30: s['corners']+=1
                if e==2 and sub in (20,21,27):
                    s['faltas']+=1; p['faltas']+=1
                    # Proxy conservador. Solo enlaza un duelo rival contiguo, sin inferir ausencias.
                    q=prev.get(mid)
                    if (sub==20 and q and q['teamId']!=tid and q['playerId'] and q['eventId']==1
                        and q['matchPeriod']==ev['matchPeriod'] and 0<=ev['eventSec']-q['eventSec']<=3):
                        individuals[mid,q['teamId'],q['playerId']]['recibidas_aprox']+=1
                if tags & {1702,1703}: s['amarillas']+=1; p['amarillas']+=1
                if tags & {1701,1703}: s['expulsiones']+=1
                if e==8:
                    s['pases']+=1
                    s['pases_buenos']+=int(1801 in tags)
                    s['centros']+=int(sub==80)
                    s['pases_largos']+=int(sub in (83,84))
                    s['tercio_final']+=int(origin.get('x',0)>=67)
                if 1401 in tags:s['intercepciones']+=1
                if e==1:s['duelos']+=1
                if 1901 in tags:s['contra']+=1
                if 1601 in tags:p['barridas']+=1
                prev[mid]=ev
            print(key,len(ms),len(evs),'eventos',min(counts.values()),'mínimo')
            games+=len(evs)
            del evs
            gc.collect()
            for m in ms:
                mid=m['wyId']
                assert counts[mid]>0 and len(m['teamsData'])==2
                for d in m['teamsData'].values():
                    tid=d['teamId']; s=teams[mid,tid]
                    common=dict(id=mid,fecha=m['dateutc'][:10],liga=league,jornada=m['gameweek'],
                                equipo=tid,nombre=names[tid],local=int(d['side']=='home'))
                    s['goles']=goals[mid,tid]
                    matches.append(dict(**common,tecnico=d['coachId'],eventos=counts[mid],
                                        **{k:s[k] for k in MET+ESTILO}))
                    form=d['formation']; subs=form.get('substitutions') or []
                    if not isinstance(subs,list): subs=[]
                    start={p['playerId']:0 for p in form.get('lineup',[])}
                    end={}
                    for change in subs:
                        start[change['playerIn']]=min(90,int(change['minute']))
                        end[change['playerOut']]=min(90,int(change['minute']))
                    for pid,minute in start.items():
                        if not pid: continue
                        stats=individuals[mid,tid,pid]
                        playerrows.append(dict(**common,jugador=pid,persona=players.get(pid,str(pid)),
                          titular=int(minute==0),min_aprox=max(0,end.get(pid,90)-minute),
                          **{k:stats[k] for k in PLAYER}))
    assert len(matches)==3652
    table('equipos.csv',sorted(matches,key=lambda r:(r['fecha'],r['id'],-r['local'])))
    table('jugadores.csv',sorted(playerrows,key=lambda r:(r['fecha'],r['id'])))
    print(games,'eventos,',len(playerrows),'actuaciones')
if __name__=='__main__': prepare()
