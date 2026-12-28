"""Lectura de pares sellados y finales conciliados, sin inferencia."""
from collections import Counter
import numpy as np
from .. import registro as r
from ..corte_sellados import check

VERSION='X13-C1'
LIMIT=300
TARGETS=('faltas','fueras','paradas')
INDEX=(4,7,9)

def pair(rows,cache,now):
    status=Counter()
    out=[]
    events=Counter(str(cache[b['id']]['event']) for b in rows if cache.get(b['id'],{}).get('event'))
    for b in rows:
        final=cache.get(b['id'])
        start=r.parse(b['inicio'])
        if now<=start or not final:
            status['sin final']+=1
            continue
        if (not final.get('event') or events[str(final['event'])]!=1 or r.parse(final['start'])!=start
            or not start<r.parse(final['checked'])<=now):
            status['revisar identidad u hora']+=1
            continue
        try:
            real=np.asarray(final['stats'],float)[:,INDEX]
        except (ValueError,TypeError,KeyError,IndexError):
            status['datos incompletos']+=1
            continue
        if (real.shape!=(2,3) or not np.isfinite(real).all() or (real<0).any()
            or not (real==np.floor(real)).all()):
            status['datos incompletos']+=1
            continue
        forecasts=np.asarray([b['V2'],b['X13']],float)[:,:,INDEX]
        check(forecasts.shape==(2,2,3) and np.isfinite(forecasts).all(),'Previsión no válida')
        out.append((start.date().isoformat(),forecasts,real))
    return out,status

def intervals(dates,delta):
    keys,ids=np.unique(dates,return_inverse=True)
    if len(keys)<2:return None
    blocks=np.zeros((len(keys),delta.shape[1]))
    np.add.at(blocks,ids,delta)
    rng=np.random.default_rng(2627)
    trials=[]
    counts=np.bincount(ids)
    for _ in range(100):
        draws=rng.integers(len(keys),size=(100,len(keys)))
        trials.append(blocks[draws].sum(1)/counts[draws].sum(1)[:,None])
    return np.quantile(np.concatenate(trials),[.025,.975],axis=0)

def compare(pairs):
    n=len(pairs)
    check(0<n<=LIMIT,'Cohorte fuera de límites')
    dates,mu,y=zip(*pairs)
    mu=np.asarray(mu)
    y=np.asarray(y)[:,None,:,:]
    hits=np.floor(mu+.5)==y
    errors=np.abs(mu-y)
    def aggregate(x):
        cols=x.mean(axis=2)
        return np.concatenate([cols,cols.mean(axis=2,keepdims=True)],axis=2)
    rates=aggregate(hits)
    mae=aggregate(errors)
    diff=np.concatenate([100*(rates[:,1]-rates[:,0]),mae[:,1]-mae[:,0]],axis=1)
    ci=intervals(dates,diff)
    verdict='Muestra insuficiente. Se requieren 300 pares completos y al menos dos fechas.'
    if n==LIMIT and ci is not None:
        if ci[0,3]>0 and diff[:,4:7].sum(0).max()<=0:
            verdict='Cumple el criterio para revisión manual. Sin activación automática.'
        else:verdict='No cumple el criterio de estadísticas. V2 se conserva.'
    return rates.mean(0),mae.mean(0),ci,verdict

def report(rows,cache,now,notes):
    pairs,issues=pair(rows,cache,now)
    n=len(pairs)
    lines=['# X13-C1 frente a V2','',f'Actualización UTC {r.iso(now)}','',
           f'**{len(rows)}/{LIMIT} sellados** y **{n} pares completos**. Faltan {LIMIT-len(rows)} por sellar.',
           f'Pendientes o en revisión {len(rows)-n}. Fechas con pares completos {len(set(p[0] for p in pairs))}.','']
    if n:
        rates,mae,ci,verdict=compare(pairs)
        lines+=['|Estadística|Casos|Aciertos V2|Aciertos X13-C1|Δ pp [IC 95 %]|MAE V2|MAE X13-C1|Δ MAE [IC 95 %]|',
                '|:--|--:|--:|--:|--:|--:|--:|--:|']
        def gap(v,k):
            value=f'{v:+.4f}'
            return value+(' (IC pendiente)' if ci is None else f' [{ci[0,k]:+.4f}, {ci[1,k]:+.4f}]')
        for i,label in enumerate(['Faltas','Fueras de juego','Paradas','Conjunto']):
            total=n*(6 if i==3 else 2)
            hits=[f'{round(t*total)} ({t:.2%})' for t in rates[:,i]]
            lines.append(f'|{label}|{total}|{hits[0]}|{hits[1]}|{gap(100*(rates[1,i]-rates[0,i]),i)}|'
                         f'{mae[0,i]:.4f}|{mae[1,i]:.4f}|{gap(mae[1,i]-mae[0,i],i+4)}|')
        lines+=['',verdict,'','Diferencia de X13-C1 menos V2. Acierto en puntos porcentuales. En MAE, menor es mejor.']
    else:lines+=['Muestra insuficiente. Sin pares completos para comparar.']
    for key,count in sorted((issues+notes).items()):lines.append(f'\n- {key} ({count})')
    return '\n'.join(lines)+'\n',n
