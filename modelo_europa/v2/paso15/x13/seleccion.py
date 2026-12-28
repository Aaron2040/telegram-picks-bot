"""Evaluación pareada. No se usa el panel para elegir variantes."""
from .ajuste import *
from .datos import HERE,dump

SECTIONS={'poisson_1X2':'P','marcador':'P','X8B_1X2':'X8',**{F[j]:F[j] for j in sp.HIST}}
def measures(section,y,x,p=None,top=None):
    h,a=y[:,:,0].T
    if section.endswith('1X2'):
        if p is None:p=distribution(x)[0] if section=='poisson_1X2' else x
        ensure(np.allclose(p.sum(1),1) and p.min()>=0,'1X2')
        winner=np.sign(a-h).astype(int)+1
        truth=np.eye(3)[winner]
        return dict(rps=(np.cumsum(p-truth,axis=1)[:,:2]**2).mean(1),
                    ll=-np.log(p[np.arange(len(p)),winner]),acierto=(p.argmax(1)==winner)*1.)
    if section=='marcador':
        if top is None:top=distribution(x)[1]
        g=y[:,:,0]
        ok=(top==g[:,None,:]).all(2)
        return dict(ll_marcador=(x-g*np.log(x)+gammaln(g+1)).sum(1),
                    acierto=ok[:,0]*1.,top3=ok.any(1)*1.)
    truth=y[:,:,F.index(section)]
    err=x-truth
    return dict(mae=np.abs(err).mean(1),acierto=(np.floor(x+.5)==np.floor(truth+.5)).mean(1),
                sesgo=err.mean(1),previsto=x.mean(1),real=truth.mean(1))

def forecast(year,test,f,s):
    with np.load(location(year,f,s)) as a:
        ensure(str(a['ids'])==json.dumps(list(map(keys,test))),'Cambio de muestra')
        return a['pred'],dict(n=int(a['n']),**json.loads(str(a['source'])))

def compare_one(section,year,test,s):
    pred,amount=forecast(year,test,SECTIONS[section],s)
    y=arrays(test)
    m=measures(section,y,pred)
    return float(np.nanmean(next(iter(m.values())))),amount

def pick():
    target=HERE/'eleccion.json'
    ensure(not target.exists(),'Selección ya congelada')
    test=cohort(universe(2024),2024)
    choices={k:{} for k in SECTIONS}
    rows=[]
    def add(section,specs):
        opts=choices[section]
        for s in specs:
            score,counts=compare_one(section,2024,test,s)
            rows.append(dict(seccion=section,variante=s['tag'],receta=name(SECTIONS[section],s),perdida=score,
                             ejemplos_previos=counts['n']))
            if s['tag'] not in opts or score<opts[s['tag']]['loss']:
                opts[s['tag']]=dict(spec=s,loss=score)
    def leader(k):return min(choices[k].values(),key=lambda item:item['loss'])['spec']
    for k,f in SECTIONS.items():add(k,grid(f))
    for tag,option in [('C','cups'),('D','second')]:
        batch={k:dict(leader(k),tag=tag,**{option:True}) for k,f in SECTIONS.items() if f in ('P','X8')}
        fit(2024,[(SECTIONS[k],s) for k,s in batch.items()])
        for k,s in batch.items():add(k,[s])
    dump(HERE/'rejilla.csv',rows)
    result={}
    for k,opts in choices.items():
        result[k]=dict(variants={t:v['spec'] for t,v in opts.items()},winner=leader(k)['tag'])
        print(k,result[k]['winner'],{t:round(v['loss'],6) for t,v in opts.items()})
    save(target,result)

if __name__=='__main__':pick()
