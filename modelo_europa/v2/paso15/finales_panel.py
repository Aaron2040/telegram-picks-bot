"""Actas de liga para la Mini App. No genera ni registra pronósticos."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import json

from . import corte_sellados as espn, registro as r

STORE = r.REG.parent / 'panel_espn.json'
LOG = r.REG.parent / 'panel_espn.log'
PLAYER = ('totalShots', 'shotsOnTarget', 'foulsCommitted', 'yellowCards',
          'goalAssists', 'foulsSuffered', 'totalGoals')


def roster(summary):
    teams = espn.sides(summary['header']['competitions'][0]['competitors'])
    clubs = {str(t['team']['id']): i for i, t in enumerate(teams)}
    out = []
    for team in summary.get('rosters') or []:
        club = clubs.get(str(team['team']['id']))
        if club is None:
            continue
        for p in team.get('roster') or []:
            if not (p.get('starter') or p.get('subbedIn')):
                continue
            name = p.get('athlete', {}).get('displayName')
            if not name:
                continue
            stats = {s['name']: s.get('value') for s in p.get('stats') or []}
            def count(field):
                n = stats.get(field)
                return int(n) if isinstance(n, (float, int)) and n >= 0 and n == int(n) else None
            out.append(dict(club=club, name=name, starter=p.get('starter'),
                            matchShirt=p.get('jersey'), own=count('ownGoals'),
                            values=[count(field) for field in PLAYER]))
    return out


def refresh(fixtures, old, now, get=espn.fetch):
    # Incluye partidos retirados de próximos que aún esperan el acta nacional.
    groups = defaultdict(list)
    cache, errors = {}, []
    for key, (league, start, home, away) in fixtures.items():
        if start + timedelta(minutes=95) > now:
            continue
        prev = old.get(key)
        if prev and r.parse(prev['start']) == start:
            cache[key] = prev
            if now - start > timedelta(days=3):
                continue
        groups[espn.LEAGUES[league], start.strftime('%Y%m%d')].append((key, start, home, away))

    def day(group):
        (code, date), matches = group
        url = espn.API + code + '/'
        found, issues = {}, []
        try:
            events = get(url + 'scoreboard?dates=' + date)['events']
        except Exception as exc:
            return found, [(code, date, type(exc).__name__)]
        for key, start, home, away in matches:
            try:
                e = espn.find(events, code, start, home, away)
                if not e:
                    issues.append((code, date, 'identidad'))
                    continue
                if not espn.ft(e):
                    continue
                summary = get(url + 'summary?event=' + str(e['id']))
                row = espn.detail(e, summary)
                if not row:
                    continue
                prev = cache.get(key)
                if prev and prev['event'] != row['event']:
                    raise ValueError('Cambio de identificador')
                try:
                    row['players'] = roster(summary)
                except (KeyError, ValueError, TypeError):
                    row['players'] = []
                    issues.append((code, date, 'plantilla'))
                if prev and row['stats'][0][0] == prev['stats'][0][0] and row['stats'][1][0] == prev['stats'][1][0]:
                    for current, prior in zip(row['stats'], prev['stats']):
                        for i, value in enumerate(current):
                            if value is None:
                                current[i] = prior[i]
                    if not row['players']:
                        row['players'] = prev['players']
                found[key] = row
            except Exception as exc:
                issues.append((code, date, type(exc).__name__))
        return found, issues

    with ThreadPoolExecutor(max_workers=4) as pool:
        for changes, issues in pool.map(day, groups.items()):
            errors.extend(issues)
            cache.update(changes)
    return cache, errors


def missing_cards(source, season, bases, now, old):
    """Recupera solo fichas anteriores a la retirada del calendario de próximos."""
    present = {r.gid(g) for g in season['games'] + season.get('historial', [])}
    schedule = r.calendar()
    wanted = set()
    for key, b in bases.items():
        if key in present or r.parse(b['inicio']) + timedelta(minutes=95) > now:
            continue
        planned = schedule.get(tuple(b['partido']))
        if (planned and r.parse(planned) != r.parse(b['inicio'])) or r.parse(b['emitido']) >= r.parse(b['inicio']):
            continue
        wanted.add(key)
    cards = {}
    def take(g):
        key = r.gid(g)
        if key not in wanted or g.get('real') is not None:
            return False
        b = bases[key]
        planned = g.get('hibrido', {}).get('previaXI', {}).get('inicio')
        if tuple(b['partido']) != r.ident(g) or (planned and r.parse(planned) != r.parse(b['inicio'])):
            return False
        cards[key] = g
        wanted.remove(key)
        return True

    for g in old.get('recuperados', {}).values():
        take(g)
    for previous in reversed(r.lotes()):
        if not wanted:
            break
        if previous >= source or not (previous/'actualizacion.json').is_file():
            continue
        snapshot = espn.read(previous/'temporada_2627.json')
        if snapshot['season'] != season['season']:
            continue
        recovered = [g for g in snapshot['games'] if take(g)]
        if recovered and (previous/'v2.json').is_file():
            extras = {r.gid(e): e for e in espn.read(previous/'v2.json')['extras'].values()}
            for g in recovered:
                extra = extras.get(r.gid(g), {})
                for field in ('posesion','bandas'):
                    if extra.get(field):
                        g[field] = dict(extra[field], real=None)
    return cards


def main():
    with r.lock(STORE):
        now = r.now()
        source = r.entrega()
        if not source:
            raise ValueError('Falta la entrega nacional')
        season = espn.read(source / 'temporada_2627.json')
        bases = r.wide(r.records())
        old = espn.read(STORE) if STORE.exists() else {}
        recovered = missing_cards(source, season, bases, now, old)
        games = season['games'] + list(recovered.values())
        fixtures = {}
        for g in games:
            if g.get('real') is not None:
                continue
            key = r.gid(g)
            b = bases.get(key)
            planned = g.get('hibrido', {}).get('previaXI', {}).get('inicio')
            if b and tuple(b['partido']) != r.ident(g):
                raise ValueError('Identidad incompatible')
            when = planned or (b and b['inicio'])
            if not when:
                continue
            start = r.parse(when)
            if b and (r.parse(b['inicio']) != start or r.parse(b['emitido']) >= start):
                continue
            fixtures[key] = (g['liga'], start, g['local'], g['visita'])
        prior = dict(old.get('rows', {}))
        # La tarea horaria también valida actas ESPN. Mantenerlas si la consulta falla.
        if espn.CACHE.exists():
            for key, row in espn.read(espn.CACHE).items():
                if key in fixtures and key not in prior and r.parse(row['start']) == fixtures[key][1]:
                    prior[key] = dict(row, players=[])
        rows, issues = refresh(fixtures, prior, now)
        if r.entrega() != source:
            raise RuntimeError('Cambió la entrega, reintentar')
        if rows != old.get('rows') or source.name != old.get('base') or recovered != old.get('recuperados', {}):
            doc = dict(base=source.name, utc=r.iso(r.now()), rows=rows, recuperados=recovered)
            espn.atomic(STORE, json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(',', ':')))
        status = f'{r.iso(r.now())} finales={len(rows)} incidencias={len(issues)} {issues[:8]}'
        print(status)
        with LOG.open('a', encoding='utf8') as stream:
            print(status, file=stream)
        if issues and not rows:
            raise RuntimeError('Sin actas verificadas')


if __name__ == '__main__':
    main()
