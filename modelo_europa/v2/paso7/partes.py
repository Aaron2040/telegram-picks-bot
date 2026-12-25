"""Normalización de listas públicas fechadas. No se guarda el cuerpo de las noticias."""
from fuentes import *
from bs4 import BeautifulSoup
import re,sys
sys.path.insert(0,str(ROOT/'modelo_europa'))
from fuentes_recientes import GER
ESP={'Racing de Santander':'R. Racing Club','Racing':'R. Racing Club','Real Racing Club':'R. Racing Club',
     'RCD Espanyol':'RCD Espanyol de Barcelona','Espanyol':'RCD Espanyol de Barcelona',
     'Celta de Vigo':'Celta','RC Celta':'Celta','RC Celta de Vigo':'Celta','Deportivo de A Coruña':'RC Deportivo',
     'Deportivo':'RC Deportivo','RC Deportivo de La Coruña':'RC Deportivo','Osasuna':'CA Osasuna',
     'Barcelona':'FC Barcelona','Betis':'Real Betis','Sevilla':'Sevilla FC','Villarreal':'Villarreal CF',
     'Atlético':'Atlético de Madrid','Alavés':'Deportivo Alavés','Valencia':'Valencia CF'}
def urls():
    base=json.loads((CACHE/'complemento_ligas.json').read_bytes())['reports']
    for k in ['GER','ESP']:
        for r in base[k].values():yield k,r['url']
    for n,v in [(5,39435),(7,39669),(8,39769),(9,39889)]:
        yield 'GER',f'https://www.bundesliga.com/de/bundesliga/news/voraussichtliche-aufstellungen-{n}-spieltag-ausfalle-verletzungen-sperren-{v}'
    for n,v in [(4,'09/01'),(7,'09/18'),(8,'10/05'),(9,'10/13')]:
        yield 'ESP',f'https://cadenaser.com/nacional/2026/{v}/laliga-fantasy-jugadores-sancionados-y-lesionados-para-la-jornada-{n}-y-posibles-sustitutos-cadena-ser/'
def doc(t):
    code,url=t
    num=int(re.search(r'(?:jornada-|aufstellungen-)(\d+)',url)[1])
    p=PUBLIC/(code+'-J'+str(num)+'.json')
    if p.exists() and code!='GER':return
    text=pull(url).decode('utf8')
    dates=re.findall(r'(?:datePublished|dateModified|modified_time|published_time)[^0-9]{0,24}(2026-\d\d-\d\d)',text)
    if not dates:print('fecha pendiente',t);return
    day=max(dates)
    soup=BeautifulSoup(text,'lxml')
    ls=[s.get_text(' ',strip=True) for s in soup.select('h2,h3,h4,p,li') if s.get_text(strip=True)]
    players=[]
    projected={}
    team=None
    for i,l in enumerate(ls):
        if code=='GER':
            if l[:3] in GER and l[3:4]==':':
                team=GER[l[:3]]
                xi=re.split(r'\s+[-–]\s+|,\s+',l[4:].strip())
                if len(xi)==11:projected[team]=xi
            if not team or not re.match(r'(?:Sie fehlen|Er fehlt|Es fehlen):',l):continue
            for name,why in re.findall(r'([^,()]+?)\s*\(([^()]+)\)',l.split(':',1)[-1]):
                what=why.lower()
                if re.search('unbekannt|privat|abstellung|aufbau|trainings|national|rückstand|leistung|wechsel|persönlich|verliehen|sonderurlaub|krank|infekt|entscheidung|grippe',what):continue
                kind='s' if 'sperre' in what else 'i'
                players.append(dict(name=name.strip(),team=team,status=kind))
            team=None
        elif l.startswith(('Sancionados:', 'Lesionados:')):
            if l.startswith('Sancionados:'):team=ESP.get(ls[i-1],ls[i-1])
            if not team:continue
            kind='s' if l.startswith('Sancionados:') else 'i'
            for name in re.split(r', | y ',l.split(':',1)[1].strip()):
                name=name.split('(')[0].strip().rstrip('.')
                if len(name)<3 or len(name)>40 or 'ningun' in name.lower():continue
                players.append(dict(name=name,team=team,status=kind))
    if players:
        p.write_text(json.dumps(dict(day=day,url=url,round=num,players=players,projected=projected),ensure_ascii=False),encoding='utf8')
        print(code,num,day,len(players),len(projected))
def download(x):
    try:doc(x)
    except Exception as exc:print(x[0],str(exc)[:70])
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(download,urls()))
