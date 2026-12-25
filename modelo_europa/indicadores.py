"""Tres cantidades exactas de distintas estadísticas, sin rangos ni ganadores."""
import numpy as np

# Estadística, perspectivas (2 = partido completo, 0/1 = local/visitante).
FIELDS=((0,(2,)),(3,(2,)),(1,(0,1)),(4,(0,1)))

# Líneas de investigación fijas, definidas antes de evaluar. Columnas por equipo y total.
LINES=((1.5,2.5),(12.5,24.5),(4.5,8.5),(4.5,9.5),(11.5,23.5),
       (1.5,4.5),(.5,.5),(1.5,3.5),(3.5,6.5),(2.5,5.5))

def line_call(counts,stat,side):
    threshold=LINES[stat][int(side==2)]
    low=int(counts[:int(threshold)+1].sum())
    high=int(counts.sum())-low
    return dict(line=threshold,over=high>low,lineHits=max(low,high))

def meets(value,entry):
    return value>entry['line'] if entry['over'] else value<entry['line']

def all_events(sim,fields=FIELDS):
    if sim.ndim!=3 or sim.shape[1]!=2 or not len(sim) or sim.shape[2]<1:
        raise ValueError("Se requieren simulaciones de dos equipos")
    rows=[]
    for stat,sides in fields:
        if stat>=sim.shape[2]:continue
        values=sim[:,:,stat]
        if stat and not values.any():continue
        for side in sides:
            data=values.sum(axis=1) if side==2 else values[:,side]
            counts=np.bincount(data.astype(int))
            option=int(counts.argmax())
            rows.append(dict(kind='total' if side==2 else 'team',side=side,stat=stat,
                             option=option,hits=int(counts[option]),n=len(sim),**line_call(counts,stat,side)))
    return sorted(rows,key=lambda item:-item['hits'])

def rank_events(sim):
    best={}
    for row in all_events(sim):
        best.setdefault(row['stat'],row)
    return list(best.values())[:3]

def breakdown(sim):
    return all_events(sim,[(stat,(0,1,2)) for stat in range(len(LINES))])

def observed(real,event):
    j,side=event['stat'],event['side']
    if side==2:return int(real[0][j]+real[1][j])
    return int(real[side][j])
