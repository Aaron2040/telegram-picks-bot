"""Fase 0. Guardar una instantánea privada separada para el curso abierto."""
from datetime import datetime, timezone
from pathlib import Path
from hashlib import sha256
import json, time
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
DEST = HERE/'privado'
CODES = 'E0 SP1 I1 D1 F1 N1 P1 B1 T1 DNK'.split()
def get(code):
    link = 'https://www.football-data.co.uk/'+('new/DNK.csv' if code=='DNK' else 'mmz4281/2627/'+code+'.csv')
    if (DEST/(code+'.csv')).exists():return
    with urlopen(link,timeout=16) as response:
        data=response.read()
    assert b'Date,' in data[:180] and b'AvgCH' in data[:1800]
    if code=='DNK':
        lines=data.splitlines(keepends=True)
        data=lines[0]+b''.join(l for l in lines[1:] if l.split(b',')[2:3]==[b'2026/2027'])
    assert len(data.splitlines())>=50
    with (DEST/(code+'.csv')).open('xb') as dest:dest.write(data)
    with (DEST/'origen.jsonl').open('a',encoding='utf8') as log:
        print(json.dumps(dict(url=link,code=code,utc=datetime.now(timezone.utc).isoformat(),sha256=sha256(data).hexdigest())),file=log)
    print(code,len(data.splitlines())-1,flush=True)

if __name__=='__main__':
    DEST.mkdir(exist_ok=True)
    for code in CODES:
        get(code)
        time.sleep(.3)
