from .fuentes import *
from ..motor import WEIGHT
from itertools import groupby
from functools import lru_cache

def group(data):
    out=defaultdict(list)
    for g in data:out[g['lg'],g['y']].append(g)
    return out

def match(games,ref):
    def triples(rows):return [(a['day'],a['h'],a['a']) for a in rows]
    def dates(rows):
        result=defaultdict(set)
        for day,h,a in triples(rows):
            result[h].add((day,0))
            result[a].add((day,1))
        return result
    def best(source,other):
        for t,s in source.items():
            scores=sorted(((len(s&d),i) for i,d in other.items()),reverse=True)
            if len(scores)>=2 and scores[0][0]>=max(10,len(s)*.65,scores[1][0]+4):
                yield t,scores[0][1]
    left,right=dates(games),dates(ref)
    back=dict(best(right,left))
    return {a:b for a,b in best(left,right) if back.get(b)==a}

def agreement(acc,tag,lg,z,ref):
    for k in z.keys()&ref.keys():
        delta=np.abs(np.subtract(z[k],ref[k]))
        acc[tag,lg,k].append((max(delta)==0,max(delta)<=1,delta.mean()))

def assemble():
    ref=group([g for y in range(2021,2026) for g in read(PR/f'{y}.json') if g['kind']=='L'])
    hf=group(read(A/'soccer.json'))
    ft=read(A/'feed.json')
    for g in ft:g['y']=int(g['day'][:4])-int(g['day'][5:7]<'07')
    feed=group(ft)
    maps=defaultdict(dict)
    ff=defaultdict(dict)
    for k,items in ref.items():
        league,y=k
        for source,lookup in [(hf,maps),(feed,ff)]:
            for t,club in match(source[k],items).items():
                ensure(lookup[y].setdefault(t,club)==club,'Club ambiguo')
    acc=defaultdict(list)
    out=[]
    report=[]
    for k,items in sorted(hf.items()):
        lg,y=k
        kind='L' if lg in LG else 'U' if lg in UE.values() else 'C'
        src={(g['day'],g['h'],g['a']):g for g in ref[k]}
        ctrl=defaultdict(list)
        for g in feed[k]:
            h,a=[ff[y].get(g[s]) for s in ['h','a']]
            if h and a:ctrl[g['day'],h,a].append(g)
        tally=Counter()
        registry=Counter((g['day'],g['h'],g['a']) for g in items)
        included=[]
        for g in items:
            if not g['z']:continue
            h,a=[maps[y].get(g[s]) for s in ['h','a']]
            if not h or not a or h==a:continue
            if registry[g['day'],g['h'],g['a']]!=1:continue
            key=(g['day'],h,a)
            prior=src.get(key)
            if kind=='L' and not prior:continue
            if prior and list(prior['z']['goles'])!=g['score']:
                tally['conflicto']+=1
                continue
            z=g['z'].copy()
            if prior:agreement(acc,'Soccer-X13',lg,z,prior['z'])
            if len(ctrl[key])==1:
                peer=ctrl[key][0]
                if peer['score']==g['score']:
                    tally['control']+=1
                    agreement(acc,'Soccer-11footy',lg,z,peer['z'])
                    for f in ('paradas','bloqueados','fueras'):
                        pair=peer['z'].get(f)
                        if not pair:continue
                        if f in z and z[f]!=pair:
                            del z[f]
                            tally['discrepancias']+=1
                        elif f not in z:
                            z[f]=pair
                            tally['suplemento']+=1
            if prior:
                for field in z.keys()-prior['z'].keys():tally[field]+=1
                prior['z']={**z,**prior['z']}
            else:
                for field in z:tally[field]+=1
                g2=game(y,lg,g['day'],h,a,dict(goles=g['score'],**z),kind)
                out.append(g2)
            included.append(z)
        report.append(dict(temporada=y,competicion=lg,tipo=kind,finales=len(items),
            con_acciones=sum(bool(g['z']) for g in items),vinculados=len(included),conflictos_gol=tally['conflicto'],
            cotejo_feed=tally['control'],pares_conflictivos_retirados=tally['discrepancias'],
            pares_aportados_feed=tally['suplemento'],**{f:tally[f] for f in F[1:]}))
    out.extend(g for rows in ref.values() for g in rows)
    ensure(len(set(keys(g) for g in out))==len(out),'Duplicados')
    dump(HERE/'cobertura.csv',report)
    controls=[]
    for (tag,lg,k),values in sorted(acc.items()):
        exact,near,mae=np.mean(values,axis=0)
        controls.append(dict(cruce=tag,liga=lg,campo=k,partidos=len(values),ambos_exactos=exact,
                             ambos_dentro_1=near,mae=mae))
    dump(HERE/'control.csv',controls)
    for kind in 'LUC':
        lines=[r for r in report if r['tipo']==kind]
        print(kind,{f:sum(r[f] for r in lines) for f in lines[0] if f not in ('temporada','competicion','tipo')})
    for tag in ('Soccer-X13','Soccer-11footy'):
        print(tag,[(k,len(s),round(np.mean(s,axis=0)[0],3)) for k in F[1:]
                   for s in [sum([v for (t,lg,col),v in acc.items() if t==tag and col==k],[])] if s])
    for kind in 'LUC':
        print(kind,Counter(g['y'] for g in out if g['kind']==kind and 'bloqueados' in g['z']))
    path=A/'union.json'
    data=sorted(out,key=keys)
    if path.exists():ensure(data==read(path),'Otra versión')
    else:save(path,data)

if __name__=='__main__':assemble()
