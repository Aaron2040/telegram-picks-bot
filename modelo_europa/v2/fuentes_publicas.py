"""Fuentes públicas auxiliares para el inventario. No se importan al modelo."""
from pathlib import Path
import csv, datetime, hashlib, json
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parent / 'fuentes'
URL = 'https://raw.githubusercontent.com/'
FILES = {'xgmind.csv': URL+'ddzyx/xgmind-football-xg-dataset/main/data/european_football_xg_matches.csv'}
for year in [2023,2024,2025]:
    for code in 'en es it de fr nl pt be tr dk'.split():
        name=f'{year}-{(year+1)%100}'
        if code in ('dk','tr'):
            country={'dk':'denmark','tr':'turkey'}[code]
            FILES[f'{name}_{code}.txt']=URL+f'openfootball/europe/master/{country}/{name}_{code}1.txt'
        elif (code,year)!=('be',2023):
            FILES[f'{name}_{code}.json']=URL+f'openfootball/football.json/master/{name}/{code}.1.json'


def fetch(item):
    name,url=item
    file=ROOT/name
    info=file.with_suffix('.info')
    if file.exists() and info.exists():
        return True
    try:
        with urllib.request.urlopen(url,timeout=24) as response:
            data=response.read(32*1024*1024+1)
            if len(data)>32*1024*1024:
                raise ValueError('Tamaño inesperado')
            meta=dict(url=url,modified=response.headers.get('Last-Modified'),
                      retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      sha256=hashlib.sha256(data).hexdigest())
        if name.endswith('.json'):
            assert json.loads(data)['matches']
        elif name.endswith('.txt'):
            assert ' v ' in data.decode('utf-8-sig')
        else:
            assert 'match_date' in next(csv.reader([data.splitlines()[0].decode('utf-8-sig')]))
        file.write_bytes(data)
        info.write_text(json.dumps(meta),encoding='utf8')
        return True
    except Exception as e:
        print(name,type(e).__name__,getattr(e,'code',''))
        return False


if __name__=='__main__':
    ROOT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        print('Fuentes descargadas',sum(pool.map(fetch,FILES.items())))
