"""Lista principal por partido. Selección independiente del resultado y de incidencias del acta."""
from math import isfinite, isclose, floor
from statistics import mean

THRESHOLD = .70
MIN_MARKETS = 2

def throw_lines(team_means, previous):
    """Proyección experimental con los desvíos emparejados de saques de partidos previos."""
    if not team_means or len(previous)<24:
        return []
    result=[]
    for side,threshold in enumerate((19.5,19.5,39.5)):
        def value(v):
            return v[side] if side<2 else sum(v)
        counts=[value(pair) for pair in previous]
        center=mean(counts)
        # Se mantiene la dispersión empírica del total, sin asumir independencia entre equipos.
        n=len(counts)
        high=sum(value(team_means)+c-center>=threshold for c in counts)
        low=n-high
        goal=floor(value(team_means)+.5)
        shifted=[max(0,floor(value(team_means)+c-center+.5)) for c in counts]
        hits=sum(v>=goal if high>low else v<=goal for v in shifted)
        result.append(dict(stat=10,side=side,line=threshold,over=high>low,lineHits=max(low,high),n=n,
                           tableTarget=goal,tableHits=hits))
    return result

def rank(lines, probabilities):
    """Una sola dirección por línea. Los filtros pueden consultar todas las opciones."""
    choices=[]
    for e in lines:
        if e['stat']==6 or not e.get('n') or e.get('lineHits') is None or not 0<=e['lineHits']<=e['n']:
            continue
        choices.append(dict(stat=e['stat'],side=e['side'],line=e['line'],over=e['over'],
                            prob=e['lineHits']/e['n'],sample=e['n']))
    if (probabilities is not None and len(probabilities)==3
            and all(isfinite(x) and 0<=x<=1 for x in probabilities)
            and isclose(sum(probabilities),1.,abs_tol=1e-6)):
        for side,p in enumerate(probabilities):
            choices.append(dict(stat='1x2',side=side,prob=p))
        for side in (0,2):
            choices.append(dict(stat='doble',side=side,prob=min(1.,probabilities[side]+probabilities[1])))
    # En empates de línea se prioriza el dato del partido. En 1X2 se conserva el orden 1, X, 2.
    choices.sort(key=lambda c:(-c['prob'],c['stat'] not in ('1x2','doble') and c['side']!=2,c['side']))
    seen=set()
    for c in choices:
        first=c['stat'] not in seen
        c['best']=first and (not seen or c['prob']>=THRESHOLD)
        c['winner']=first
        seen.add(c['stat'])
    remaining=MIN_MARKETS-sum(c['best'] for c in choices)
    if remaining>0:
        # Cuando falta una destacada, primero se considera el resultado o los goles.
        others=[c for c in choices if c['winner'] and not c['best']]
        others.sort(key=lambda c:c['stat'] not in ('1x2','doble',0))
        for c in others[:remaining]:
            c['best']=True
    return choices

def outcome(game,pick):
    """(Valor real, acierto). Las cifras en duda no participan en el denominador."""
    final=game.get('real')
    if not final:return None,None
    stat,side=pick['stat'],pick['side']
    if stat in ('1x2','doble'):
        a,b=final[0][0],final[1][0]
        if a is None or b is None:return None,None
        actual=0 if a>b else 1 if a==b else 2
        return actual,actual==side or (stat=='doble' and actual==1)
    if stat==10:
        pair=(game.get('bandas') or {}).get('real')
        if not pair:return None,None
    else:
        pair=[team[stat] for team in final]
    if any(v is None or not isfinite(v) for v in pair):return None,None
    value=sum(pair) if side==2 else pair[side]
    if any(k==stat and side in (s,2) for s,k,*_ in game.get('acta',{}).get('differences',[])):
        return value,None
    return value,value>pick['line'] if pick['over'] else value<pick['line']

def markets(profile, lines, sim=None):
    """Anclar a la tabla cuando el primer candidato es una cantidad.

    Identificamos el líder antes de consultar el acta. En ese partido también se
    revisan las otras cantidades destacadas para evitar que otra línea fácil
    ocupe automáticamente el primer lugar al recalcular. Los filtros conservan
    las líneas exploratorias restantes.
    """
    throws = profile.get('_saques', [])
    choices = rank([*lines, *throws], profile.get('probabilidad'))
    if not choices or choices[0]['stat'] in ('1x2', 'doble'):
        return choices
    if __package__:
        from . import umbrales
    else:
        import umbrales
    means = profile.get('medias') or profile.get('estimacion')
    counts = None
    leader = choices[0]
    for c in choices:
        stat, side = c['stat'], c['side']
        if not c['best'] or stat in ('1x2', 'doble'):
            continue
        if c is not leader and c['prob'] < THRESHOLD:
            c['best'] = False
            continue
        if stat == 10:
            row = next(t for t in throws if t['side'] == side)
            if 'tableHits' not in row:
                continue
            goal, hits = row['tableTarget'], row['tableHits']
        elif means:
            goal = umbrales.target(means, stat, side)
            if goal == 0 and c['over']:
                c['best'] = False
                continue
            if counts is None:
                counts = umbrales.get_counts(profile, c['sample'], sim)
            hits = counts[stat*3+side][int(c['over'])]
        else:
            continue
        # La línea interna es estricta y la etiqueta del panel inclusiva.
        c.update(target=goal, line=goal-.5 if c['over'] else goal+.5, prob=hits/c['sample'])
        c['best'] = c['prob'] >= THRESHOLD or c is leader
        c['reference'] = c['best'] and c['prob'] < THRESHOLD
    # Si la referencia pierde la primera posición, mostrar también el mejor
    # resultado cuando sea más probable y no haya alternativas sobre el corte.
    if not any(c['best'] and c['prob'] >= THRESHOLD for c in choices):
        result = next((c for c in choices if c['stat'] in ('1x2','doble')), None)
        if result and result['prob'] > leader['prob']:
            result['best'] = True
    choices.sort(key=lambda c: -c['prob'])
    seen = set()
    for c in choices:
        c['winner'] = c['stat'] not in seen
        seen.add(c['stat'])
    return choices

def category(pick):
    if pick['stat']=='doble':
        return '1X' if pick['side']==0 else '2X'
    return str(pick['stat'])


def throw_coverage(history):
    """Misma población desde J2 que el comparador de cantidades."""
    observed = [(g, pair) for g, pair in history if not g.get('sinPrevia')]
    errors = []
    for g, pair in observed:
        expected = g['bandas'].get('previsto')
        if expected is not None:
            errors.extend(abs(floor(x + .5) - actual) for x,actual in zip(expected,pair))
    return dict(partidos=len(observed), ligas=len({g['liga'] for g,_ in observed}),
                pruebas=len(errors)//2, aciertos=errors.count(0),
                mae=round(mean(errors),3) if errors else None)


def prepare(data):
    games=data['games']+data.get('historial',[])
    history=[(g,g['bandas']['real']) for g in games if (g.get('bandas') or {}).get('real')]
    if 'cobertura_bandas' in data:
        data['cobertura_bandas'].update(throw_coverage(history))
    report=data.get('validacionMovil')
    if report:
        for group in [report['temporada'],*report['ligas'].values(),*report['jornadas'].values()]:
            group['principales']=[0,0,0]
            group['porMercado']={}
    for g in games:
        if g.get('sinPrevia'):continue
        forecast=(g.get('bandas') or {}).get('previsto')
        if forecast:
            previous=[pair for m,pair in history if m['fecha']<g['fecha'] and (m['liga']!=g['liga'] or m['jornada']<g['jornada'])]
            extra=throw_lines(forecast,previous)
            for p in [g]+[g[k] for k in ('base','estilo','duelo','copas','hibrido','movil','v2') if g.get(k)]:
                p['_saques']=extra
                if p.get('ensayo'):p['ensayo']['_saques']=extra
        p=g.get('movil')
        if not report or (g.get('jornada') or 0)<2 or not g.get('real') or not p or not p.get('desglose'):continue
        scored=[(category(x),outcome(g,x)[1]) for x in markets(p,p['desglose']) if x['best']]
        week=report['jornadas']
        for group in (report['temporada'],report['ligas'][g['liga']],week.get(str(g['jornada']),week.get(g['jornada']))):
            if group is None:continue
            for market,hit in scored:
                for r in (group['principales'],group['porMercado'].setdefault(market,[0,0,0])):
                    r[0]+=int(hit is True)
                    r[1]+=int(hit is not None)
                    r[2]+=int(hit is None)
