"""Cortes históricos de disponibilidad por fecha de publicación, solo investigación privada."""
from pathlib import Path
import urllib.request, json, io, csv, time, collections
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[3]
CACHE=ROOT/'modelo_europa/datos/openmatchday_2627'
PUBLIC=Path(__file__).parent/'fuentes'
PUBLIC.mkdir(exist_ok=True)
BASE={'ENG':('oladeeayo/pl-catalogue','data/2026-27/players.csv'),
      'NED':('TopMarx/eredivisie','data/2026/csv/players.csv'),
      'POR':('TopMarx/ligaportugal','data/2026/csv/players.csv')}
def cuts():
    info=json.loads((CACHE/'complemento_ligas.json').read_bytes())['reports']
    info['ENG']=json.loads((CACHE/'contexto.json').read_bytes())['reports']
    for code,(repo,path) in BASE.items():
        for date,r in sorted(info[code].items()):
            yield code,date,'https://raw.githubusercontent.com/'+repo+'/'+r['revision']+'/'+path
def pull(url):
    with urllib.request.urlopen(url,timeout=25) as r:return r.read()
def fetch(item):
    code,day,url=item
    dst=PUBLIC/(code+day+'.json')
    if dst.exists():return 'cached'
    try:
        rows=list(csv.DictReader(io.StringIO(pull(url).decode('utf-8-sig'))))
        statuses=collections.Counter(r['status'] for r in rows)
        fields='first_name second_name name web_name player_name player_id full_name team team_name status'.split()
        players=[{k:r[k] for k in fields if k in r} for r in rows if r['status'] in ('i','s')]
        dst.write_text(json.dumps(dict(url=url,day=day,statuses=statuses,players=players),ensure_ascii=False),encoding='utf8')
        return 'ok'
    except (OSError,ValueError,KeyError) as e:return str(e)[:62]
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:print(collections.Counter(pool.map(fetch,cuts())))
