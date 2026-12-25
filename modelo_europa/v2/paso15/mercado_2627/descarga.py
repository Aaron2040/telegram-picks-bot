"""Una copia independiente de la fuente 2026/27. No cambia los cortes de H1/H2."""
from datetime import datetime,timezone
from pathlib import Path
import sys,csv,hashlib,json,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'historicos'))
from descarga_fd import get,BASE,CODES

def download():
    out=HERE/'privado'
    out.mkdir(exist_ok=True)
    for code in CODES+['DNK']:
        target=out/(code+'.csv')
        if target.exists():continue
        route='new/DNK.csv' if code=='DNK' else 'mmz4281/2627/'+code+'.csv'
        data=get(route)
        if code=='DNK':
            lines=data.splitlines(keepends=True)
            data=lines[0]+b''.join(line for line in lines[1:] if b'2026/2027' in line)
        if b'Date' not in data[:500] or len(data.splitlines())<50:raise ValueError('Revisar '+code)
        with target.open('xb') as f:f.write(data)
        with (out/'origen.jsonl').open('a',encoding='utf8') as f:
            print(json.dumps(dict(code=code,url=BASE+route,utc=datetime.now(timezone.utc).isoformat(),
                                  sha256=hashlib.sha256(data).hexdigest())),file=f)
        print(code,len(data.splitlines())-1,flush=True)
        time.sleep(.25)

if __name__=='__main__':download()
