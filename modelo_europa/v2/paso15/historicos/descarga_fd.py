"""Descarga manual por lotes de los CSV oficiales para el uso autorizado por el titular."""
import csv
import hashlib
import io
import json
import re
import time
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import urlopen

FD=Path(__file__).resolve().parents[3]/'datos/footballdata'
BASE='https://www.football-data.co.uk/'
CODES='E0 SP1 I1 D1 F1 N1 P1 B1 T1'.split()

def get(url):
    for i in range(3):
        try:
            with urlopen(BASE+url,timeout=24) as response:
                data=response.read()
            if not data or b"<html" in data[:900].lower():raise ValueError(url)
            return data
        except (OSError,ValueError):
            if i==2:raise
            time.sleep(i+1)

def run():
    FD.mkdir(parents=True,exist_ok=True)
    files=[(f'{season}/{code}.csv',f'mmz4281/{season}/{code}.csv') for season in ['2324','2425','2526'] for code in CODES]
    files.append(('DNK.csv','new/DNK.csv'))
    for name,route in files:
        path=FD/name
        if path.exists():continue
        path.parent.mkdir(exist_ok=True)
        try:
            data=get(route)
            if b'Date' not in data[:500] or b'Home' not in data[:500]:raise ValueError(name)
            if name=='DNK.csv':
                lines=data.splitlines(keepends=True)
                selected=[l for l in lines[1:] if re.search(rb'202[345][/-](?:20)?2?[456]',l.split(b',',3)[2])]
                if len(selected)<400:
                    print(lines[0][:150],lines[1][:80],flush=True)
                    raise ValueError('Temporadas danesas')
                data=lines[0]+b''.join(selected)
            with path.open('xb') as f:f.write(data)
            with (FD/'origen.jsonl').open('a',encoding='utf8') as out:
                out.write(json.dumps(dict(url=BASE+route,archivo=name,descarga=datetime.now(timezone.utc).isoformat(),sha256=hashlib.sha256(data).hexdigest()))+'\n')
            print(name,len(data),flush=True)
            time.sleep(.3)
        except (ValueError,OSError) as exc:print('Revisar',name,type(exc).__name__,str(exc)[:80],flush=True)
    if any(not (FD/name).is_file() for name,_ in files):raise SystemExit(1)
if __name__=='__main__':run()
