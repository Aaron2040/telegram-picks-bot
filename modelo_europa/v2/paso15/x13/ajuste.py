from .motor import *
from .datos import save, json, digest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

def config(tag='A',half=180,short=False):
    return dict(tag=tag,start=2023 if tag=='A' else 2021,half=half,short=short,cups=False,second=False)

def name(f,s):
    return f+'-'+str(s['start'])+('-3' if s['short'] else '-all')+('-U' if s['cups'] else '')+('-D' if s['second'] else '')+('-'+str(s['half']) if f=='P' else '')

def location(year,f,s):return PR/f"{year}-{name(f,s)}.npz"

def universe(year):
    data=sum([read(PR/f'{y}.json') for y in range(2021,year+1)],[])
    if year==2026:
        from .referencia import later
        data.extend(later()[0])
    return sorted(data,key=keys)

def cohort(data,year):return [g for g in data if g['kind']=='L' and g['y']==year]

def store(year,f,s,pred,count,source,test):
    target=location(year,f,s)
    ensure(len(test)==len(pred) and np.isfinite(pred).all(),'Cohorte incompleta')
    with target.open('xb') as fp:
        np.savez(fp,pred=pred,n=count,source=json.dumps(source),ids=json.dumps(list(map(keys,test))))

def run(args):
    year,f,s=args
    data=universe(year)
    test=cohort(data,year)
    rows=select(data,year,s)
    if f=='P':
        pred=poisson(rows,year,s['half'])
        count=sum(g['y']<year for g in rows)
    else:
        pred,count=cat(rows,year)
    store(year,f,s,pred,count,freq(rows,year),test)
    print('Listo',year,name(f,s),count,flush=True)

def fit(year,jobs):
    tasks={(name(f,s)):(year,f,s) for f,s in jobs if not location(year,f,s).exists()}
    big=[a for a in tasks.values() if a[1] in ('P','X8')]
    small=[a for a in tasks.values() if a[1] not in ('P','X8')]
    with ProcessPoolExecutor(max_workers=3) as pool:
        results=[pool.submit(run,job) for job in big]
        if small:
            data=universe(year)
            test=cohort(data,year)
            bundle=features([g for g in data if g['kind']=='L' and g['y']>=min(s['start'] for _,_,s in small)])
            for _,f,s in small:
                mu,n=stat(bundle,year,s,F.index(f))
                store(year,f,s,mu,n,{'L_prev':n},test)
                print('Listo',year,name(f,s),n,flush=True)
        for r in results:r.result()

def grid(f):
    for code,short in [('A',False),('B',False),('B',True)]:
        if code=='B' and f in ('faltas','amarillas'):continue
        for half in ([180,365] if f=='P' else [180]):
            yield config(code,half,short)

FAMILIES=['P','X8']+[F[j] for j in sp.HIST]

if __name__=='__main__':
    fit(2024,[(f,s) for f in FAMILIES for s in grid(f)])
