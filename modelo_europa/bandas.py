"""Saques de banda, uso privado de las muestras aportadas por el usuario o descargadas por él.
No redistribuir las fuentes. Los huecos permanecen nulos.
"""
import json,zipfile
import numpy as np
import actual as a
CODES={'England~Premier League':'Premier League','Spain~LaLiga':'LaLiga','Italy~Serie A':'Serie A','Germany~Bundesliga':'Bundesliga','Netherlands~Eredivisie':'Eredivisie','Belgium~Belgian Pro League':'Bélgica','Portugal~Primeira Liga':'Primeira Liga','Turkiye~Süper Lig':'Süper Lig','France~Ligue 1':'Ligue 1','Denmark~Superliga':'Superliga'}
ALIASES=dict(line.split('=',1) for line in """Gaziantep FK=Gaziantep
Beşiktaş=Besiktas
Hull City=Hull
Tottenham Hotspur=Spurs
Espanyol=RCD Espanyol de Barcelona
Celta Vigo=Celta
Benfica=SL Benfica
Amed Sportif=Amedspor
Goztepe=Göztepe
Kasımpaşa=Kasimpasa
Bayern Munich=FC Bayern München
Werder Bremen=SV Werder Bremen
Inter=Internazionale
Royal Antwerp=Antwerp
Oud-Heverlee Leuven=OH Leuven
Eyupspor=Eyüpspor
Newcastle United=Newcastle
Sevilla=Sevilla FC
Racing Santander=R. Racing Club
İstanbul Başakşehir=Istanbul Basaksehir
Erzurumspor FK=Erzurumspor
Augsburg=FC Augsburg
Paderborn=SC Paderborn 07
Bayer Leverkusen=Bayer 04 Leverkusen
Elversberg=SV 07 Elversberg
Mainz 05=1. FSV Mainz 05
FC Cologne=1. FC Köln
AFC Bournemouth=Bournemouth
Coventry City=Coventry
Leeds United=Leeds
Manchester City=Man City
SK Beveren=Waasland-Beveren
Valencia=Valencia CF
Excelsior=Excelsior Rotterdam
AZ Alkmaar=AZ
AC Milan=Milan
Como 1907=Como
Cercle Brugge=Cercle Brugge KSV
Zulte Waregem=Zulte-Waregem
Osasuna=CA Osasuna
Villarreal=Villarreal CF
Alverca=FC Alverca
Gil Vicente=Gil Vicente FC
AS Roma=Roma
Sporting Charleroi=Royal Charleroi SC
Genk=Racing Genk
Lommel=Lommel SK
Raal La Louviere=RAAL La Louvière
SC Heerenveen=sc Heerenveen
Barcelona=FC Barcelona
Arouca=FC Arouca
Gençlerbirliği=Gençlerbirligi
Corum FK=Çorum
NEC Nijmegen=N.E.C. Nijmegen
Malaga=Málaga CF
Cambuur=SC Cambuur
Ipswich Town=Ipswich
Nottingham Forest=Nott'm Forest
Freiburg=SC Freiburg
St.Truiden=Sint-Truidense
Kortrijk=KV Kortrijk
Atletico Madrid=Atlético de Madrid
Nacional=CD Nacional
Moreirense=Moreirense FC
Rizespor=Çaykur Rizespor
Manchester United=Man Utd
Union Berlin=1. FC Union Berlin
Hoffenheim=TSG Hoffenheim
Union St.Gilloise=Union St.-Gilloise
Deportivo Alaves=Deportivo Alavés
Elche=Elche CF
Getafe=Getafe CF
Levante=Levante UD
CF Estrela da Amadora=Estrela Amadora
Maritimo=Marítimo M.
Westerlo=KVC Westerlo
Gent=KAA Gent
Schalke 04=FC Schalke 04
Borussia M'gladbach=Borussia Mönchengladbach
PSV Eindhoven=PSV
Deportivo A Coruna=RC Deportivo
Vitoria de Guimaraes=Vitória SC""".splitlines())

def source(games):
    finished={a.matchkey(g):g for g in games if g['real'] is not None}
    records={}
    for path in sorted(a.CACHE.glob('muestra_7d_*.zip')):
        with zipfile.ZipFile(path) as archive:
            stats={}
            for s in a.records(archive.read('match_stats.csv')):
                if s.get('throw_ins') not in (None,''):
                    value=int(s['throw_ins'])
                    if value>=0:stats[s['eid'],s['team']]=value
            for m in a.records(archive.read('matches.csv')):
                code=m['country']+'~'+m['competition']
                if code not in CODES or m['status']!='FT':continue
                names=[ALIASES.get(t,t) for t in (m['home_name'],m['away_name'])]
                key=(CODES[code],m['kickoff_utc'][:10],*names)
                if key not in finished:continue
                goals=[int(m['score_home']),int(m['score_away'])]
                if [r[0] for r in finished[key]['real']]!=goals:continue
                counts=[stats.get((m['eid'],s)) for s in ('1','2')]
                if None in counts or sum(counts)==0:continue
                records[key]=counts
    return records

def design(g):
    c=g.get('estilo',g)['contexto']
    def side(p):
        return [(p.get('possession',50)-50)/10,(p.get('accuracy',80)-80)/10,
                (p.get('pace',3)-3)/1.5,((p.get('crosses') or 4)-4)/2]
    x=np.asarray([side(p) for p in c]).clip(-2,2)
    return np.column_stack([np.ones(2),[1,-1],x,x[::-1]])

def train(g,previous):
    # Se aprende de días ya terminados. La muestra inicial se comparte entre ligas.
    if len(previous)<24 or not any(m['liga']==g['liga'] for m,_ in previous):
        return None
    x=np.vstack([design(m) for m,_ in previous])
    y=np.array([v for _,v in previous]).ravel()
    penalty=np.diag([0.,10.]+[40.]*8)
    beta=np.linalg.solve(x.T@x+penalty,x.T@y)
    return np.maximum(0,design(g)@beta).round(3).tolist()

def enrich(data):
    games=data['games']+data['historial']
    records=source(games)
    pool=[(g,records[a.matchkey(g)]) for g in games if a.matchkey(g) in records and not g.get('sinPrevia')]
    tested=[]
    for g in games:
        key=a.matchkey(g)
        observed=records.get(key)
        past=[(m,y) for m,y in pool if m['fecha']<g['fecha'] and (m['liga']!=g['liga'] or m['jornada']<g['jornada'])]
        expected=train(g,past) if not g.get('sinPrevia') else None
        if observed is not None and expected is not None:
            tested.append(np.abs(np.floor(np.array(expected)+.5)-observed))
        g['bandas']=dict(real=observed,previsto=expected,muestra=len(past))
    data['cobertura_bandas']=dict(partidos=len(records),ligas=len({k[0] for k in records}),pruebas=len(tested),
          mae=round(float(np.mean(tested)),3) if tested else None,aciertos=int((np.asarray(tested)==0).sum()) if tested else 0)
    return data['cobertura_bandas']
