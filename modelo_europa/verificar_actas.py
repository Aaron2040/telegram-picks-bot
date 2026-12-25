"""Cruce por liga, día y equipos. El marcador nunca es la clave de identificación."""
import actual as a
import json, csv, zipfile, bandas, actas, os
import numpy as np
from pathlib import Path
from collections import Counter,defaultdict
from fuentes_recientes import name
import unicodedata,re
LEAGUE=dict(zip(a.FOLDERS, 'eng.1 esp.1 ita.1 ger.1 fra.1 ned.1 por.1 bel.1 tur.1 den.1'.split()))

p=a.CACHE/'comprobacion'
def fold(s):
 return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',s).lower())
def events(f):
 return [e for file in p.glob(f[:3]+'??????.json') for e in json.loads(file.read_bytes())]
EMAP = dict(zip("AFC Bournemouth|Brighton & Hove Albion|Coventry City|Ipswich Town|Leeds United|Newcastle United|Tottenham Hotspur|Alavés|Atlético Madrid|Deportivo|Málaga|Bayern Munich|FC Cologne|Hamburg SV|Mainz|Schalke 04|Brest|Le Havre AC|Stade Rennais|Troyes|Ajax Amsterdam|Feyenoord Rotterdam|Académico de Viseu|Braga|Gil Vicente|Vitória de Guimaraes|Amed SFK|Erzurum BB".split('|'),"Bournemouth|Brighton|Coventry|Ipswich|Leeds|Newcastle|Spurs|Deportivo Alavés|Atlético de Madrid|RC Deportivo|Málaga CF|FC Bayern München|1. FC Köln|Hamburger SV|1. FSV Mainz 05|FC Schalke 04|Stade Brestois 29|Havre Athletic Club|Stade Rennais FC|ESTAC Troyes|Ajax|Feyenoord|Académico|SC Braga|Gil Vicente FC|Vitória SC|Amedspor|Erzurumspor".split('|')))
def matches(f, keys):
 teams={fold(t):t for k in keys for t in k[1:]}
 result={}
 for mid,day,pair in events(f):
  names=[pair[s][1] for s in ('home','away')]
  key=(day,*(teams.get(fold(EMAP.get(t,name(f[:3],t)))) for t in names))
  if key not in keys:continue
  if key in result:raise ValueError('Duplicado')
  result[key]=(mid,pair)
 return result

from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import time,collections

def get_month(x):
 f,month=x
 file=p/(f[:3]+month+'.json')
 if file.exists() and (month < str(a.TODAY)[:7].replace('-','') or time.time()-file.stat().st_mtime<18000):return
 try:
  time.sleep(.38)
  d=json.load(urlopen('https://site.api.espn.com/apis/site/v2/sports/soccer/'+LEAGUE[f]+'/scoreboard?dates='+month,timeout=12))
  record=[]
  for e in d['events']:
   c=e['competitions'][0]
   if e['status']['type']['completed'] and e['date'][:7].replace('-','')==month:
    record.append([e['id'],e['date'][:10],{s['homeAway']:[s['team']['id'],s['team']['displayName'],s['score'],s.get('statistics',[])] for s in c['competitors']}])
  if record:file.write_text(json.dumps(record,ensure_ascii=False),encoding='utf8')
 except Exception as err:print(f[:3],month,str(err)[:40])

from urllib.request import urlopen
from urllib.error import HTTPError
import time,threading
stop=threading.Event()
def detail(x):
 code,mid=x
 file=p/('resumen'+mid+'.json')
 if file.exists():return 'cache'
 if stop.is_set():return 'paused'
 try:
  time.sleep(.6)
  url=f'https://site.api.espn.com/apis/site/v2/sports/soccer/{code}/summary?event={mid}'
  event=json.load(urlopen(url,timeout=12))
  c=event['header']['competitions'][0]
  assert str(c['id'])==mid and c['status']['type']['completed']
  doc=dict(day=c['date'][:10],source=url,mid=mid,teams={})
  for t in event['rosters']:
   team=t['team']['id']
   box=next(s for s in event['boxscore']['teams'] if s['team']['id']==team)
   stats={s['name']:s['displayValue'] for s in box['statistics']}
   players=[]
   for pl in t['roster']:
    players.append([pl['athlete']['id'],pl['athlete']['displayName'],str(pl.get('jersey') or ''),int(pl['starter']),int(pl['subbedIn']),{s['name']:int(s['value']) for s in pl.get('stats',[])}])
   doc['teams'][t['homeAway']]=dict(team=team,players=players,stats=stats)
  if len(doc['teams'])!=2:return 'partial'
  file.write_text(json.dumps(doc,ensure_ascii=False),encoding='utf-8')
  return 'ok'
 except HTTPError as e:
  if e.code==429:stop.set()
  return str(e.code)
 except Exception as e:return type(e).__name__
fields=['totalShots','shotsOnTarget','wonCorners','foulsCommitted','yellowCards','redCards','offsides','blockedShots','saves']
indiv=dict(zip('goals shots sot fouls_committed yellow assists fouls_suffered red own_goals saves'.split(),'totalGoals totalShots shotsOnTarget foulsCommitted yellowCards goalAssists foulsSuffered redCards ownGoals saves'.split()))

def save(file, obj):
    tmp=file.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    tmp.replace(file)

def second_source(full):
    ext=defaultdict(dict)
    for path in sorted(a.CACHE.glob('muestra_7d_*.zip')):
        with zipfile.ZipFile(path) as z:
            if not {'matches.csv','xg_games.csv','xg_team_stats.csv'}.issubset(z.namelist()):continue
            games={};vault={}
            for m in a.records(z.read('matches.csv')):
                code=m['country']+'~'+m['competition']
                if code not in bandas.CODES or m['status']!='FT':continue
                key=(bandas.CODES[code],m['kickoff_utc'][:10],*[bandas.ALIASES.get(t,t) for t in [m['home_name'],m['away_name']]])
                if key in full:games[m['eid']]=key
            for g in a.records(z.read('xg_games.csv')):
                key=games.get(g['eid'])
                if key and g['start_utc'][:10]==key[1] and g['status']=='Ended' and [int(float(g['score_'+s])) for s in ('home','away')]==[t[0] for t in full[key]]:
                    vault[g['gid']]=key
            labels=['','Total Shots','Shots On Target','Corners','Fouls','Yellow Cards','Red Cards','Offsides','Shots Blocked','Goalkeeper Saves']
            for r in a.records(z.read('xg_team_stats.csv')):
                if r['period']=='match' and r['gid'] in vault and r['stat'] in labels[1:] and r['value_num'] and r['side'] in ('home','away'):
                    ext[vault[r['gid']]][int(r['side']=='away'),labels.index(r['stat'])]=int(float(r['value_num']))
    return ext

def audit(refresh=False):
    p.mkdir(exist_ok=True)
    events_by_league={f:{a.identity(f,r):r for r in a.read(f,'results',raw=True)
                        if np.isfinite(a.values(r)).all() and r['date']<=str(a.TODAY)} for f in a.FOLDERS}
    raw={(a.FOLDERS[f],*k):a.values(r).astype(int).tolist() for f,rs in events_by_league.items() for k,r in rs.items()}
    other=second_source(raw)
    if refresh:
        tasks=[(f,m) for f,rs in events_by_league.items() for m in sorted({k[0][:7].replace('-','') for k in rs})]
        with ThreadPoolExecutor(2) as pool:list(pool.map(get_month,tasks))
        jobs=sorted([(k[0],LEAGUE[f],mid) for f,rs in events_by_league.items() for k,(mid,_) in matches(f,rs).items()
                     if k[0]>=str(a.TODAY-a.timedelta(days=8)) and not (p/('resumen'+mid+'.json')).exists()],reverse=True)
        with ThreadPoolExecutor(2) as pool:list(pool.map(detail,[(c,mid) for _,c,mid in jobs[:30]]))
    book={};notes=[];checks=Counter()
    for f,rs in events_by_league.items():
        ps=defaultdict(dict)
        for r in a.read(f,'players',raw=True):
            ps[a.identity(f,r),r['side']][r['player_id']]=r
        for k,(mid,pair) in matches(f,rs).items():
            key=(a.FOLDERS[f],*k)
            vals=raw[key]
            if any(int(pair[s][2])!=vals[i][0] for i,s in enumerate(('home','away'))):
                notes.append([*key,'','Marcador','Diferente','ESPN','Revisar'])
                continue
            checks['marcador']+=1
            file=p/('resumen'+mid+'.json')
            d=json.loads(file.read_bytes()) if file.exists() else None
            if d and (d['mid']!=mid or d['day']!=k[0] or any(d['teams'][s]['team']!=pair[s][0] for s in pair)):d=None
            entry={'id':mid,'full':bool(d),'differences':[]}
            if d:checks['acta']+=1
            for i,s in enumerate(('home','away')):
                stats={v['name']:v['displayValue'] for v in pair[s][3]}
                if d:stats.update(d['teams'][s]['stats'])
                for j,n in enumerate(fields,1):
                    if n in stats and str(stats[n]).isdigit():
                        if int(stats[n])!=vals[i][j]:
                            notes.append([*key,k[i+1],n,vals[i][j],stats[n],'Revisar ESPN'])
                            entry['differences'].append([i,j,int(stats[n]),'ESPN'])
                        else:checks[n]+=1
                if not d:continue
                side=s[0].upper()
                roster=ps[k,side]
                selected=[pl for pl in d['teams'][s]['players'] if pl[3] or pl[4]]
                if not roster or {v[0] for v in selected}!=set(roster):continue
                for pid,player,jersey,starter,sub,values in selected:
                    record={}
                    if jersey.isdigit() and 0<int(jersey)<1000:
                        record['jersey']=jersey
                        checks['dorsales']+=1
                    for label,n in indiv.items():
                        if n not in values:continue
                        if roster[pid].get(label) in ('',None):
                            record[label]=values[n]
                            checks['recuperados_'+label]+=1
                        elif int(roster[pid][label])!=values[n]:
                            notes.append([*key,player,label,roster[pid][label],values[n],'Revisar jugador ESPN'])
                    entry.setdefault('players',{})[side+pid]=record
            for (i,j),val in other.get(key,{}).items():
                if val==vals[i][j]:continue
                fix=actas.FIXES.get(k)
                if fix and i==0 and j==3 and val==6 and vals[i][j]==7:
                    entry['correction']=fix[2]
                    decision='6 según '+fix[2]
                elif (k[0], k[1],i,j,val)==('2026-12-20','Arsenal',0,3,3):
                    decision='4 según Sky Sports'
                else:
                    decision='Fuentes difieren'
                    entry['differences'].append([i,j,val,'Sports Data Vault'])
                notes.append([*key,k[i+1],fields[j-1],vals[i][j],val,decision])
            book[actas.key(f,k)]=entry
    checks['segunda_fuente']=len(other)
    print(dict(checks),len(notes),flush=True)
    if not book:return
    save(a.CACHE/'verificacion.json',book)
    folder=a.OUT.parent/('fuentes_'+a.SEASON)
    folder.mkdir(exist_ok=True,parents=True)
    save(folder/'cobertura.json',dict(checks))
    with (folder/'discrepancias.csv').open('w',encoding='utf-8-sig',newline='') as file:
        w=csv.writer(file,delimiter=';')
        w.writerow(['Liga','Fecha','Local','Visita','Club o jugador','Indicador','Registro inicial','Otra fuente','Decisión'])
        w.writerows(notes)

if __name__=='__main__':
    import sys
    audit('--actualizar' in sys.argv)
