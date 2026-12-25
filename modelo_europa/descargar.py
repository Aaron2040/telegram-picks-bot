"""Datos abiertos de Pappalardo y Massucco (2019), Figshare. Ver FUENTES.md."""
import hashlib
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'datos'
FILES=[
    ('matches.zip',14464622,'51d80beb17480919f69a53a0152c2d71'),
    ('teams.json',15073697,'1381ff9449f21105090729cf0e086b5b'),
    ('players.json',15073721,'f28ddf6326281efeda6488b2169f5609'),
    ('tags.csv',21385239,'e7acb14918d00e40c80a898b1da8fc39'),
    ('events.csv',21385245,'46daf16100ece0c743eedc9adcfea162'),
    ('events.zip',14464685,'7c20e8647e7eda58d7838a0c7b1ec6ab'),
]

def download():
    DATA.mkdir(exist_ok=True)
    for name,ident,checksum in FILES:
        target=DATA/name
        if target.is_file() and hashlib.md5(target.read_bytes()).hexdigest()==checksum:
            continue
        for base in ['https://ndownloader.figshare.com/files/','https://figshare.com/ndownloader/files/','https://api.figshare.com/v2/file/download/']:
            try:
                with urllib.request.urlopen(base+str(ident),timeout=90) as response:
                    raw=response.read()
                if hashlib.md5(raw).hexdigest()!=checksum:
                    raise ValueError(f'Tamaño o contenido inesperado {len(raw)}')
                target.write_bytes(raw)
                print(name,len(raw),flush=True)
                break
            except (OSError,ValueError) as e:
                print(name,str(e)[:120],flush=True)
        else:
            raise RuntimeError(name)
if __name__=='__main__': download()
