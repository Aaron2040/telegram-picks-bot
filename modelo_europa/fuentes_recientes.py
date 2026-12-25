"""Cortes de 2026/27, solo datos de club. XG Mind CC BY 4.0 y TopMarx Fantasy.
Cada revisión solo entra a partir del día UTC posterior a su publicación.
"""
import json, time, urllib.request, io, csv, collections, math
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

ARCH='ddzyx/xgmind-football-xg-dataset'
XGP='data/european_football_xg_matches.csv'
PLAY='data/2026/csv/players.csv'
FANT={'NED':'TopMarx/eredivisie','POR':'TopMarx/ligaportugal'}
def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(url,timeout=22) as r:return r.read()
        except OSError:
            if i==2:raise
            time.sleep(1+i)
def rows(data):
    return csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
def revisions(repo,file):
    url=f'https://api.github.com/repos/{repo}/commits?path={file}&per_page=100'
    seen={}
    for r in json.loads(get(url)):
        day=r['commit']['committer']['date'][:10]
        if '2026-07-01'<=day<'2027-07-01':seen.setdefault(day,r['sha'])
    return seen
def from_revision(repo,file,sha):
    return rows(get(f'https://raw.githubusercontent.com/{repo}/{sha}/{file}'))

LEAGUES={'ENG':('England','Premier League'),'ESP':('Spain','La Liga'),'ITA':('Italy','Serie A'),
         'GER':('Germany','Bundesliga'),'FRA':('France','Ligue 1'),'NED':('Netherlands','Eredivisie'),
         'POR':('Portugal','Primeira Liga'),'BEL':('Belgium','Jupiler Pro League'),
         'TUR':('Turkey','Süper Lig'),'DEN':('Denmark','Superliga')}

def refresh(folder):
    folder.mkdir(exist_ok=True,parents=True)
    def save(job):
        code,day,repo,file,sha=job
        p=folder/(code+'_'+day+'.json')
        if p.exists() and json.loads(p.read_bytes())['sha']==sha:return
        try:
            data=from_revision(repo,file,sha)
            if code=='xg':
                countries={name:c for c,name in LEAGUES.values()}
                output=[[r[k] for k in ['match_date','country','league','home_team','away_team','home_score','away_score','xg_home','xg_away']]
                        for r in (dict(v,country=v.get('country') or countries.get(v['league'])) for v in data) if r.get('season_year')=='2026' and '2026-07-01'<=r['match_date']<day
                        and (r['country'],r['league']) in LEAGUES.values() and r['xg_home'] and r['xg_away']]
                if not output:raise ValueError('archivo sin xG')
            else:
                members=collections.defaultdict(list)
                for r in data:members[r['team_name']].append(r['status'])
                output={t:s.count('i') for t,s in members.items() if len(s)>=11 and 'a' in s}
                if len(output)!=18:raise ValueError('faltan clubes')
            tmp=p.with_suffix('.tmp')
            tmp.write_text(json.dumps(dict(sha=sha,day=day,values=output)),encoding='utf8')
            tmp.replace(p)
        except Exception as e:print('Sin revisión',code,day,str(e)[:50])
    jobs=[]
    for code,repo,file in [('xg',ARCH,XGP)]+[(k,v,PLAY) for k,v in FANT.items()]:
        rev=revisions(repo,file)
        jobs.extend((code,day,repo,file,sha) for day,sha in rev.items())
    with ThreadPoolExecutor(5) as ex:list(ex.map(save,jobs))
    print('Cortes disponibles',collections.Counter(p.name.split('_')[0] for p in folder.glob('*.json')))

# Equivalencias explícitas. Se verifica el resultado solo como control de identidad
# del partido ya finalizado; el pronóstico no recibe ese marcador hasta el día siguiente.
def mapping(left,right):
    a,b=left.split('|'),right.split('|')
    assert len(a)==len(b)
    return dict(zip(a,b))
ALIAS={
'ENG':mapping('Hull City|Manchester City|Manchester United|Nottingham Forest|Tottenham',"Hull|Man City|Man Utd|Nott'm Forest|Spurs"),
'ESP':mapping('Alaves|Atletico Madrid|Barcelona|Celta Vigo|Deportivo La Coruna|Elche|Espanyol|Getafe|Levante|Malaga|Osasuna|Racing Santander|Sevilla|Valencia|Villarreal','Deportivo Alavés|Atlético de Madrid|FC Barcelona|Celta|RC Deportivo|Elche CF|RCD Espanyol de Barcelona|Getafe CF|Levante UD|Málaga CF|CA Osasuna|R. Racing Club|Sevilla FC|Valencia CF|Villarreal CF'),
'ITA':mapping('AC Milan|AS Roma|Inter','Milan|Roma|Internazionale'),
'GER':mapping('1899 Hoffenheim|Bayer Leverkusen|Bayern München|FSV Mainz 05|SV Elversberg|Union Berlin|Werder Bremen','TSG Hoffenheim|Bayer 04 Leverkusen|FC Bayern München|1. FSV Mainz 05|SV 07 Elversberg|1. FC Union Berlin|SV Werder Bremen'),
'FRA':mapping('Angers|Auxerre|Estac Troyes|Le Havre|Le Mans|Lens|Lille|Lorient|Lyon|Marseille|Monaco|Nice|Paris Saint Germain|Rennes|Strasbourg|Toulouse','Angers SCO|AJ Auxerre|ESTAC Troyes|Havre Athletic Club|Le Mans FC|RC Lens|LOSC Lille|FC Lorient|Olympique Lyonnais|Olympique de Marseille|AS Monaco|OGC Nice|Paris Saint-Germain|Stade Rennais FC|RC Strasbourg Alsace|Toulouse FC'),
'NED':mapping('AZ Alkmaar|Cambuur|Excelsior|GO Ahead Eagles|Groningen|Heerenveen|NEC Nijmegen|PSV Eindhoven|Twente|Utrecht|N.E.C.','AZ|SC Cambuur|Excelsior Rotterdam|Go Ahead Eagles|FC Groningen|sc Heerenveen|N.E.C. Nijmegen|PSV|FC Twente|FC Utrecht|N.E.C. Nijmegen'),
'POR':mapping('Academico Viseu|Alverca|Arouca|Benfica|Casa Pia|Estoril|Estrela|Famalicao|GIL Vicente|Guimaraes|Maritimo|Moreirense|Nacional|Rio Ave','Académico|FC Alverca|FC Arouca|SL Benfica|Casa Pia AC|Estoril Praia|Estrela Amadora|FC Famalicão|Gil Vicente FC|Vitória SC|Marítimo M.|Moreirense FC|CD Nacional|Rio Ave FC'),
'BEL':mapping('Cercle Brugge|Charleroi|Club Brugge KV|Genk|Gent|Kortrijk|Lommel United|SK Beveren|St. Truiden|Union St. Gilloise|Zulte Waregem','Cercle Brugge KSV|Royal Charleroi SC|Club Brugge|Racing Genk|KAA Gent|KV Kortrijk|Lommel SK|Waasland-Beveren|Sint-Truidense|Union St.-Gilloise|Zulte-Waregem'),
'TUR':mapping('Amed|Başakşehir|Beşiktaş|Erzurumspor FK|Gaziantep FK|Gençlerbirliği S.K.|Kasımpaşa|Rizespor|Çorum FK','Amedspor|Istanbul Basaksehir|Besiktas|Erzurumspor|Gaziantep|Gençlerbirligi|Kasimpasa|Çaykur Rizespor|Çorum'),
'DEN':mapping('Aarhus|Brondby|FC Copenhagen|FC Nordsjaelland|Lyngby|Odense|Silkeborg|Sonderjyske|Viborg','AGF|Brøndby IF|F.C. København|FC Nordsjælland|Lyngby Boldklub|Odense Boldklub|Silkeborg IF|Sønderjyske Fodbold|Viborg FF')}
def name(c,n):return ALIAS[c].get(n,n)

# Fuentes: comunicados de Bundesliga.com. Solo lesiones identificadas.
GER=mapping('B04|SCP|SGE|TSG|FCU|RBL|BMG|BVB|ELV|SCF|S04|VFB|FCA|M05|SVW|HSV|KOE|FCB',
 'Bayer 04 Leverkusen|SC Paderborn 07|Eintracht Frankfurt|TSG Hoffenheim|1. FC Union Berlin|RB Leipzig|Borussia Mönchengladbach|Borussia Dortmund|SV 07 Elversberg|SC Freiburg|FC Schalke 04|VfB Stuttgart|FC Augsburg|1. FSV Mainz 05|SV Werder Bremen|Hamburger SV|1. FC Köln|FC Bayern München')
def germany():
    result={}
    for i,(day,article,nums) in enumerate([
        ('2026-11-20',40039,'B04:1 SCP:1 SGE:0 TSG:4 FCU:2 RBL:1 BMG:5 BVB:4 ELV:0 SCF:1 S04:4 VFB:2 FCA:4 M05:1 SVW:5 HSV:5'),
        ('2026-11-27',40151,'SVW:6 BMG:4 M05:2 FCU:4 HSV:5 FCB:5 KOE:6 ELV:1 SCP:0 S04:5 VFB:0 SGE:0 SCF:1 RBL:2 TSG:5 FCA:5 BVB:4 B04:1'),
        ('2026-12-04',40258,'FCB:6 SCP:0 RBL:1 M05:2 B04:1 BMG:6 SCF:1 TSG:4 FCA:3 KOE:7 FCU:3 HSV:4 SGE:1 SVW:6 S04:7 BVB:5 ELV:3 VFB:3'),
        ('2026-12-11',40358,'BVB:6 FCA:1 VFB:3 FCU:3 KOE:5 RBL:4 SCP:1 ELV:1 BMG:3 SGE:2 M05:1 SCF:2 TSG:4 FCB:5 SVW:7 B04:1'),
        ('2026-12-18',40460,'B04:1 SGE:1 SCP:2 M05:2 KOE:6 ELV:0 HSV:4 RBL:3 BVB:4 SCF:2 VFB:3 FCU:3 TSG:3 S04:1 BMG:1')
    ],10):
        result[day]=dict(clubs={GER[v[:3]]:int(v[4:]) for v in nums.split()},
            url=f'https://www.bundesliga.com/de/bundesliga/news/voraussichtliche-aufstellungen-{i}-spieltag-ausfalle-verletzungen-sperren-{article}')
    return result

def compile_cuts(a):
    folder=a.CACHE/'cortes'
    reports={'GER':germany(),**json.loads((a.ROOT/'partes_2627.json').read_bytes())}
    xg={c:{} for c in LEAGUES}
    for path in sorted(folder.glob('*.json')):
        code=path.name.split('_')[0]
        packet=json.loads(path.read_bytes())
        day=packet['day']
        if code in FANT:
            reports.setdefault(code,{})[day]=dict(clubs={name(code,k):v for k,v in packet['values'].items()},revision=packet['sha'])
            continue
        if code!='xg':continue
        for d,country,league,h,v,gh,gv,xh,xv in packet['values']:
            code=next((c for c,t in LEAGUES.items() if t==(country,league)),None)
            if not code or d>=day or not all(0<=float(y)<15 for y in (xh,xv)):continue
            k='|'.join((d,name(code,h),name(code,v)))
            xg[code].setdefault(k,dict(day=day,goals=[int(float(gh)),int(float(gv))],xg=[float(xh),float(xv)]))
    for f in a.FOLDERS:
        code=f[:3]
        known={'|'.join(a.identity(f,r)):[int(r['ft_home']),int(r['ft_away'])] for r in a.read(f,'results')}
        xg[code]={k:v for k,v in xg[code].items() if known.get(k)==v['goals']}
    out=dict(reports=reports,xg=xg,updated=str(a.TODAY))
    write(a.CACHE/'complemento_ligas.json',out)
    print('XG Mind',[(c,len(rows)) for c,rows in xg.items()])
    print('Informes',[(c,len(rows)) for c,rows in reports.items()])

def write(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf8')
    tmp.replace(path)

# Fichas completas solo para los huecos de la temporada auditada.
def complete(a):
    leagues={'DEN':'den.1','ENG':'eng.1','ESP':'esp.1','TUR':'tur.1','POR':'por.1'}
    out={}
    for mid in [401874459,401874474,401874514,401874512,401874478,401874475,401879202,401882765,401885360,401888220,401885362]:
        doc=a.CACHE/f'final_{mid}.json'
        code=json.loads(doc.read_bytes())['league'] if doc.exists() else ('POR' if mid==401885362 else 'DEN')
        path=a.ROOT.parent/'tmp'/f'summary{mid}.json'
        d=json.loads(path.read_bytes() if path.exists() else get(
            f'https://site.api.espn.com/apis/site/v2/sports/soccer/{leagues[code]}/summary?event={mid}'))
        event=d['header']['competitions'][0]
        assert event['status']['type']['completed'] and int(event['id'])==mid
        clubs={r['homeAway']:r for r in event['competitors']}
        teams={r['homeAway']:r for r in d['rosters']}
        box={r['team']['id']:r['statistics'] for r in d['boxscore']['teams']}
        date=event['date'][:10]
        home,away=[name(code,teams[s]['team']['displayName']) for s in ['home','away']]
        if mid==401885362:
            assert home=='FC Famalicao' and away=='FC Porto' and date=='2026-12-21'
            home='FC Famalicão'
        result={'date':date,'home':home,'away':away,'source':'ESPN'}
        players=[]
        for s in ['home','away']:
            result['ft_'+s]=clubs[s]['score']
            team=teams[s]
            result[s+'_formation']=team.get('formation')
            cols={r['name']:r['displayValue'] for r in box[team['team']['id']]}
            for field,col in zip('shots target corners fouls yellow red offsides blocked_shots saves possession passes passes_acc'.split(),
                                 'totalShots shotsOnTarget wonCorners foulsCommitted yellowCards redCards offsides blockedShots saves possessionPct totalPasses accuratePasses'.split()):
                result[s+'_'+field]=cols[col]
            for p in team['roster']:
                if not p['starter'] and not p.get('subbedIn'):continue
                stats={v['name']:str(int(v['value'])) for v in p['stats']}
                player=dict(date=date,home=home,away=away,player_id=p['athlete']['id'],name=p['athlete']['displayName'],
                            side=s[0].upper(),position=p['position']['abbreviation'],starter=str(int(p['starter'])))
                for field,col in zip('shots sot fouls_committed yellow assists fouls_suffered'.split(),
                                     'totalShots shotsOnTarget foulsCommitted yellowCards goalAssists foulsSuffered'.split()):
                    player[field]=stats.get(col,'')
                players.append(player)
            assert sum(p['starter']=='1' and p['side']==s[0].upper() for p in players)==11
        f=next(k for k in a.FOLDERS if k.startswith(code))
        if mid==401885362 and not doc.exists():
            assert any(a.identity(f,r)==(date,home,away) for r in a.read(f,'fixtures'))
            write(doc,dict(league=code,results=[result],players=players))
        assert any(a.identity(f,r)==(date,home,away) and r['ft_home']==result['ft_home'] and r['ft_away']==result['ft_away'] for r in a.read(f,'results')),(date,home,away)
        out[str(mid)]=dict(league=code,results=[result],players=players)
    write(a.CACHE/'alineaciones.json',out)

if __name__=='__main__':
    import actual as a, sys
    assert a.SEASON=='2627'
    if '--descargar' in sys.argv:refresh(a.CACHE/'cortes')
    compile_cuts(a)
    complete(a)
