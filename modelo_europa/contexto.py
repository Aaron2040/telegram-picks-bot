"""Variables observables antes del encuentro, sin consultar el once de ese partido."""
from collections import defaultdict, Counter
from datetime import date
import json
import numpy as np

def age(day,old):
    return (date.fromisoformat(day)-date.fromisoformat(old)).days

class Context:
    def __init__(self,folder,path,rows,identity):
        data=json.loads(path.read_bytes()) if path.exists() else {}
        self.games=data.get('matches',{}).get(folder,{})
        self.reports=data.get('reports',{}) if folder.startswith('ENG_') else {}
        aux=path.with_name('complemento_ligas.json')
        ext=json.loads(aux.read_bytes()) if aux.exists() else {}
        self.xg=ext.get('xg',{}).get(folder[:3],{})
        if not self.reports:self.reports=ext.get('reports',{}).get(folder[:3],{})
        self.teams=defaultdict(list)
        self.starts=defaultdict(dict)
        for p in rows:
            if p.get('starter')!='1':continue
            k=identity(folder,p)
            self.starts[k,p['side']][p['player_id']]=(p['name'],p.get('position',''),int(p.get('shots') or 0))

    def add(self,k,r):
        extra=self.games.get('|'.join(k),{})
        versions=[]
        if r.get('home_xg') and r.get('away_xg'):
            versions.append((k[0],[float(r[s+'_xg']) for s in ('home','away')],'Open Matchday'))
        if extra.get('xg'):
            versions.append(('2026-11-10' if extra.get('source')=='11footy' else k[0],extra['xg'],extra['source']))
        supplement=self.xg.get('|'.join(k))
        if supplement and supplement['goals']==[int(r['ft_home']),int(r['ft_away'])]:
            versions.append((supplement['day'],supplement['xg'],'XG Mind'))
        for i,name in enumerate(k[1:]):
            side=['home','away'][i]+'_'
            starters=self.starts[k,'HA'[i]]
            if len(starters)!=11:starters={}
            passes=max(float(r[side+'passes']),1)
            crosses=r.get(side+'crosses')
            system=r.get(side+'formation') or extra.get('form',[None,None])[i]
            inferred=False
            if not system and starters:
                pos=[item[1].split('-')[0] for item in starters.values()]
                lines=[sum(p in group for p in pos) for group in [('CD','LB','RB','SW'),('LM','RM','CM','DM','AM'),('LF','RF','CF','F')]]
                if sum(lines)==10 and min(lines)>0 and 3<=lines[0]<=5:
                    system='-'.join(map(str,lines))
                    inferred=True
            self.teams[name].append(dict(day=k[0],xi=starters,form=system,inferred=inferred,
                versions=[(d,pair[::1-2*i],src) for d,pair,src in versions],
                crosses=100*float(crosses)/passes if crosses else None,
                pace=100*float(r[side+'shots'])/passes, possession=float(r[side+'possession']),
                accuracy=100*float(r[side+'passes_acc'])/passes))

    def before(self,name,day):
        history=self.teams[name]
        assert history[-1]['day']<day
        recent=history[-5:]
        def mean(field,default):
            vals=[r[field] for r in recent if r[field] is not None]
            return round(float(np.mean(vals)),2) if vals else default
        xhist=[]
        for r in history:
            if age(day,r['day'])>65:continue
            for d,xg,src in r['versions']:
                if d<day:
                    xhist.append(dict(xg=xg,source=src,day=r['day'],published=d))
                    break
        xhist=xhist[-8:]
        xgf=xga=None
        if xhist:
            xgf,xga=np.mean([r['xg'] for r in xhist],axis=0).round(3).tolist()
        # Los informes del mismo día podrían haberse publicado tras el pitido inicial.
        stamp=max((d for d in self.reports if 0<age(day,d)<=10 and name in self.reports[d]['clubs']),default=None)
        injuries=self.reports[stamp]['clubs'][name] if stamp else None
        xis=[r['xi'] for r in recent if r['xi']]
        usual=[];retained=defenders=forwards=production=None
        if xis:
            # Once habitual: frecuencia ponderada por actualidad, un portero.
            weights=Counter()
            profiles={}
            for i,xi in enumerate(xis):
                for pid,(label,pos,_) in xi.items():
                    profiles[pid]=(label,pos)
                    weights[pid]+=1+.25*i
            order=[p for p,w in weights.most_common()]
            goalies=[p for p in order if profiles[p][1]=='G']
            ids=(goalies[:1]+[p for p in order if p not in goalies])[:11]
            usual=[profiles[p][0] for p in ids]
            production=round(sum(xi[p][2] for xi in xis for p in ids if p in xi)/len(xis),2)
            defenders=sum(profiles[p][1].startswith(('CD','LB','RB','SW')) for p in ids)
            forwards=sum(profiles[p][1].startswith(('F','CF','LF','RF')) for p in ids)
            if len(xis)>1:
                retained=round(float(np.mean([len(x.keys()&y.keys()) for x,y in zip(xis,xis[1:])])),2)
        form=next((r for r in reversed(history) if r['form'] and age(day,r['day'])<=60),None)
        crosses=mean('crosses',None)
        profile=dict(xg=xgf,xga=xga,n=len(xhist),through=xhist[-1]['day'] if xhist else None,
                     xgSources=sorted({r["source"] for r in xhist}),published=max((r["published"] for r in xhist),default=None),
                     estimated=bool(form and form["inferred"]),injured=injuries,report=stamp,usual=usual,retained=retained,formation=form['form'] if form else None,
                     formDate=form['day'] if form else None,pace=mean('pace',3.),crosses=crosses,
                     possession=mean('possession',50.),accuracy=mean('accuracy',80.))
        def val(v,center):
            return v if v is not None else center
        # Neutralidad y variables de disponibilidad, sin imputar cero bajas ni cero xG.
        conf=len(xhist)/(len(xhist)+3)
        features=[conf*(val(xgf,1.4)-1.4),conf*(val(xga,1.4)-1.4),conf,
                  val(injuries,4)-4,int(stamp is not None),val(retained,8),val(production,9),
                  val(defenders,4),val(forwards,1),profile['pace'],val(crosses,4),profile['accuracy'],
                  profile['possession'],int(bool(xis))]
        return np.array(features,dtype=float),profile
