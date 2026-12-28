"""Solo catálogos CC0 de OpenFootball. Mantener las copias fuera de Git."""
import json, urllib.request, urllib.error, concurrent.futures as cf, time
from pathlib import Path
P=Path(__file__).resolve().parent/'privado'/'of'
FILES={'ENG2':'england/master/{s}/2-championship.txt','GER2':'deutschland/master/{s}/2-bundesliga2.txt',
       'ITA2':'italy/master/{s}/2-serieb.txt','ESP2':'espana/master/{s}/2-liga2.txt','BEL2':'belgium/master/{s}/be2.txt',
       'ENG_FA':'england/master/{s}/facup.txt','ENG_EFL':'england/master/{s}/eflcup.txt',
       'GER_DFB':'deutschland/master/{s}/cup.txt','ITA_CI':'italy/master/{s}/cup.txt',
       'ESP_REY':'espana/master/{s}/cup.txt','BEL_BE':'belgium/master/{s}/becup.txt'}
for lg,n,cc in [('FRA','france','fr'),('POR','portugal','pt'),('NED','netherlands','nl'),('TUR','turkey','tr'),('DEN','denmark','dk')]:
    for suffix,label in [('2','2'),('cup','_'+cc.upper())]:
        FILES[lg+label]='europe/master/'+n+'/{s}_'+cc+suffix+'.txt'
for k,code in [('cl','UCL'),('el','UEL'),('conf','UECL')]:
    FILES[code]='champions-league/master/{s}/'+k+'.txt'
def fetch(pair):
    y,code=pair
    file=P/f'{y}_{code}.txt'
    if file.exists():return 'cache'
    s=f'{y}-{y%100+1}'
    path=FILES[code].format(s=s)
    for _ in range(2):
        try:
            with urllib.request.urlopen('https://raw.githubusercontent.com/openfootball/'+path,timeout=10) as f:
                b=f.read(1000000)
            if not b or b'<html' in b:raise ValueError('contenido')
            file.write_bytes(b)
            return 'ok'
        except urllib.error.HTTPError as e:
            if e.code==404:return 'ausente'
        except OSError:pass
        time.sleep(1)
    return 'error'
if __name__=='__main__':
    from collections import Counter
    P.mkdir(parents=True,exist_ok=True)
    jobs=[(y,c) for y in range(2021,2026) for c in FILES]
    with cf.ThreadPoolExecutor(5) as pool:
        out=list(pool.map(fetch,jobs))
    print(Counter(out),[job for job,st in zip(jobs,out) if st=='error'])
