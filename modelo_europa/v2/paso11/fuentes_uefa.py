"""Actualiza únicamente las copias públicas para el laboratorio. Sin acceso al bot."""
from pathlib import Path
from datetime import datetime,timezone
import requests,json,concurrent.futures
HERE=Path(__file__).resolve().parent
DATA=HERE/'fuentes'
DATA.mkdir(exist_ok=True)
codes={'champions':'uefa.champions','europa':'uefa.europa','conference':'uefa.europa.conf'}
def fetch(pair):
    league,mode=pair
    part=codes[league]
    url=(f'https://site.api.espn.com/apis/v2/sports/soccer/{part}/standings?season=2026' if mode=='tabla' else
         f'https://site.api.espn.com/apis/site/v2/sports/soccer/{part}/scoreboard?dates={mode}')
    r=requests.get(url,timeout=18);r.raise_for_status()
    d=r.json()
    if mode=='tabla':
        assert len(d['children'][0]['standings']['entries'])==36
    obj=dict(fuente=url,consulta=datetime.now(timezone.utc).isoformat(),respuesta=d)
    tmp=DATA/f'{league}_{mode}.tmp'
    tmp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
    tmp.replace(tmp.with_suffix('.json'))
    print(league,mode,len(d.get('events',[])) if mode!='tabla' else 36)
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch,[(k,j) for k in codes for j in ('tabla','202609','202610','202611','202612','202701','202702') if not (k=='conference' and j in ('202609','202701'))]))
