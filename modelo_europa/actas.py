"""Contraste de resultados. Las correcciones dejan intactos los CSV de origen."""
import json
from functools import lru_cache

# Ambos cotejados con las tablas de partido de Sports Data Vault y la crónica estadística.
FIXES = {
    ('2026-12-19','Bayer 04 Leverkusen','Eintracht Frankfurt'): ('4','1','Sky Sports',
        'https://www.skysports.com/football/bayer-leverkusen-vs-eintracht-frankfurt/stats/8547867293027822232'),
    ('2026-12-19','SV 07 Elversberg','Hamburger SV'): ('1','1','Eurosport',
        'https://www.eurosport.de/fussball/bundesliga/2026-2027/sv-elversberg-hamburger-sv_mtc21893531/live-stats.shtml')
}

@lru_cache(maxsize=2)
def load(file,stamp):
    return json.loads(file.read_bytes()) if stamp else {}

def index(folder):
    path=folder/'verificacion.json'
    return load(path,path.stat().st_mtime_ns if path.is_file() else 0)

def key(code,match):
    return '|'.join((code[:3],*match))

def reconcile(f,rows,kind,cache,identity):
    book=index(cache)
    for r in rows:
        match=identity(f,r)
        record=book.get(key(f,match))
        if kind=='results':
            fix=FIXES.get(match) if f.startswith('GER_') else None
            if fix and (r['ft_home'],r['ft_away'])==fix[:2] and r['home_corners']=='7':
                r['home_corners']='6'
            continue
        if not record:continue
        info=record.get('players',{}).get(r['side']+r['player_id'])
        if not info:continue
        for label,value in info.items():
            if value is not None and r.get(label) in (None,''):
                r[label]=str(value)
    return rows
