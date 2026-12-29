"""Cuotas prepartido para investigación privada. Sin dependencias de X16."""
import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
from math import isfinite
from pathlib import Path
import re
import sqlite3
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent / 'privado'
UTC = timezone.utc
LEAGUES = {
    'ENG': ('premier-league', 'E0'), 'ESP': ('la-liga', 'SP1'),
    'ITA': ('serie-a', 'I1'), 'GER': ('bundesliga', 'D1'),
    'FRA': ('ligue-1', 'F1'), 'NED': ('eredivisie', 'N1'),
    'POR': ('primeira-liga', 'P1'), 'BEL': ('pro-league', 'B1'),
    'TUR': ('super-lig', 'T1'), 'DEN': ('superliga', 'DNK')
}
DIV = {div: k for k, (_, div) in LEAGUES.items()}
FD = 'https://football-data.co.uk/fixtures.csv'
BASE = 'https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/'
OM = {k: f'{BASE}{k}_1_{name}/odds_markets_2627.csv' for k, (name, _) in LEAGUES.items()}
MARKETS = ('1x2', 'goles', 'corners', 'amarillas')


def now():
    return datetime.now(UTC)


def iso(t):
    if t.tzinfo is None:
        raise ValueError('Hora sin zona')
    return t.astimezone(UTC).isoformat(timespec='microseconds')


@dataclass(frozen=True)
class Quote:
    source: str
    league: str
    home: str
    away: str
    start: datetime
    captured: datetime
    book: str
    market: str
    line: float | None
    prices: tuple


def records(text, required):
    reader = csv.DictReader(StringIO(text.lstrip('\ufeff')))
    if not set(required.split()).issubset(reader.fieldnames or []):
        raise ValueError('Cabecera CSV inesperada')
    for row in reader:
        yield {k: (v or '').strip() for k, v in row.items() if k}


def add(rows, source, league, home, away, start, captured, book, market, line, prices):
    if not (league in LEAGUES and home and away and home != away and book and start > captured):
        return
    try:
        odds = tuple(float(p) for p in prices)
        if len(odds) != (3 if market == '1x2' else 2) or not all(1 < p <= 100000 for p in odds):
            return
        if market != '1x2':
            line = float(line)
            if not isfinite(line) or line < 0:
                return
    except (TypeError, ValueError):
        return
    rows.append(Quote(source, league, home, away, start, captured, book, market, line, odds))


def open_matchday(text, league, t):
    """El identificador incluye el inicio UTC. La columna time de fixtures usa otra zona."""
    groups = defaultdict(lambda: defaultdict(set))
    for r in records(text, 'match_id event_id bookmaker market scope line selection odds'):
        if r['scope'] != 'full_time' or not r['event_id']:
            continue
        kind = r['market']
        if kind == 'home_draw_away' and not r['line']:
            market, line = '1x2', None
        elif kind == 'over_under':
            market, line = 'goles', r['line']
        else:
            continue
        key = (r['match_id'], r['event_id'], r['bookmaker'], market, line)
        groups[key][r['selection']].add(r['odds'])
    rows = []
    for (match, _, book, market, line), sides in groups.items():
        found = re.fullmatch(league + r'_(\d{8}T\d{4})_(.+)_vs_(.+)', match)
        if not found:
            continue
        when, home, away = found.groups()
        start = datetime.strptime(when, '%Y%m%dT%H%M').replace(tzinfo=UTC)
        order = ('home', 'draw', 'away') if market == '1x2' else ('over', 'under')
        if all(len(sides[k]) == 1 for k in order):
            add(rows, 'OM', league, home, away, start, t, book, market, line,
                [next(iter(sides[k])) for k in order])
    return rows


def football_data(text, t):
    london = ZoneInfo('Europe/London')
    rows = []
    for r in records(text, 'Div Date Time HomeTeam AwayTeam B365H B365D B365A B365>2.5 B365<2.5'):
        if r['Div'] not in DIV:
            continue
        try:
            dt = datetime.strptime(r['Date'] + ' ' + r['Time'], '%d/%m/%Y %H:%M')
        except ValueError:
            continue
        if dt.replace(tzinfo=london, fold=0).utcoffset() != dt.replace(tzinfo=london, fold=1).utcoffset():
            continue
        start = dt.replace(tzinfo=london).astimezone(UTC)
        for book in ('B365', 'BFE', 'BFD', 'BV', 'BW', 'PP', 'SKB', 'PS', 'WH'):
            prefix = (rows, 'FD', DIV[r['Div']], r['HomeTeam'], r['AwayTeam'], start, t,
                      'bet365' if book == 'B365' else book)
            add(*prefix, '1x2', None, [r.get(book + k) for k in 'HDA'])
            add(*prefix, 'goles', 2.5, [r.get(book + k) for k in ('>2.5', '<2.5')])
    return rows


def extra(text, t):
    """Solo archivos aportados localmente con procedencia y captura explícitas."""
    rows = []
    for r in records(text, 'league home away start_utc captured_utc source book market line over under'):
        if r['market'] not in ('corners', 'amarillas') or not r['source']:
            continue
        start, captured = [datetime.fromisoformat(r[k]) for k in ('start_utc', 'captured_utc')]
        if not start.tzinfo or not captured.tzinfo:
            raise ValueError('Falta zona horaria en el complemento')
        if captured <= t < start:
            add(rows, 'local/' + r['source'], r['league'], r['home'], r['away'], start,
                captured, r['book'], r['market'], r['line'], [r['over'], r['under']])
    return rows


def prepare(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS cuotas (
          fuente TEXT, liga TEXT, local TEXT, visita TEXT, inicio TEXT, captura TEXT,
          casa TEXT, mercado TEXT, linea TEXT, precios TEXT, registrado TEXT,
          CHECK (captura <= registrado AND registrado < inicio),
          PRIMARY KEY (fuente,liga,local,visita,inicio,captura,casa,mercado,linea)
        ) WITHOUT ROWID;
        CREATE INDEX IF NOT EXISTS proximos ON cuotas(inicio);
        CREATE TRIGGER IF NOT EXISTS sin_edicion BEFORE UPDATE ON cuotas
          BEGIN SELECT RAISE(ABORT,'Registro inmutable'); END;
        CREATE TRIGGER IF NOT EXISTS sin_borrado BEFORE DELETE ON cuotas
          BEGIN SELECT RAISE(ABORT,'Registro inmutable'); END;
        CREATE TABLE IF NOT EXISTS intentos (fuente TEXT, instante TEXT, PRIMARY KEY(fuente,instante));
        CREATE TABLE IF NOT EXISTS actividad (instante TEXT, origen TEXT, estado TEXT);
    """)


def save(db, rows, t):
    before = db.total_changes
    with db:
        db.executemany("""INSERT INTO cuotas VALUES(?,?,?,?,?,?,?,?,?,?,?)
                          ON CONFLICT DO NOTHING""",
                       [(q.source, q.league, q.home, q.away, iso(q.start), iso(q.captured),
                         q.book, q.market, '' if q.line is None else str(q.line),
                         json.dumps(q.prices), iso(t)) for q in rows if q.captured <= t < q.start])
    return db.total_changes - before


def reserve(db, source, t):
    # Cuenta intentos, incluso si falla Chrome. El bloqueo evita carreras de dos procesos.
    with db:
        db.execute('BEGIN IMMEDIATE')
        prev = [datetime.fromisoformat(row[0]) for row in db.execute(
            'SELECT instante FROM intentos WHERE fuente=? ORDER BY instante DESC LIMIT 2', (source,))]
        if source == 'FD':
            if t.weekday() not in (1, 4) or t.hour < (14 if t.weekday() == 1 else 18):
                return False
            if len(prev) == 2 and t - prev[-1] < timedelta(days=7):
                return False
        elif source != 'OM' or t.hour < 3:
            return False
        if prev and prev[0].date() >= t.date():
            return False
        db.execute('INSERT INTO intentos VALUES(?,?)', (source, iso(t)))
        return True


def coverage(db, t, source=None):
    matches = defaultdict(set)
    for src, lg, home, away, start, market in db.execute(
            'SELECT DISTINCT fuente,liga,local,visita,inicio,mercado FROM cuotas WHERE inicio>?',
            (iso(t),)):
        if source is None or src == source:
            matches[lg, market].add((home, away, start))
    return {lg: tuple(len(matches[lg, m]) for m in MARKETS) for lg in LEAGUES}


def allowed(url):
    return url == FD or url in OM.values()


def download(page, url):
    """Una navegación de Chrome. Admite CSV presentado como texto o adjunto."""
    from playwright.sync_api import Error
    if not allowed(url):
        raise ValueError('Origen no permitido')
    downloads = []
    handler = downloads.append
    page.on('download', handler)
    try:
        try:
            response = page.goto(url, wait_until='domcontentloaded')
        except Error as exc:
            if not downloads and 'Download is starting' not in str(exc):
                raise
            file = downloads[0] if downloads else page.wait_for_event('download')
            if file.url != url or file.failure():
                raise ValueError('Descarga no válida')
            payload = file.path().read_bytes()
            file.delete()
            try:
                return payload.decode('utf-8-sig')
            except UnicodeDecodeError:
                return payload.decode('cp1252')
        if response.status == 404 and url in OM.values():
            return None
        if response.status != 200 or page.url != url:
            raise ValueError(f'HTTP {response.status} o redirección')
        return page.locator('body').inner_text()
    finally:
        page.remove_listener('download', handler)


def log(db, stamp, source, status):
    with db:
        db.execute('INSERT INTO actividad VALUES(?,?,?)', (iso(stamp), source, status))


def run(db, fetch, clock=now):
    ok = True
    for source, urls in [('OM', OM), ('FD', {'todas': FD})]:
        if not reserve(db, source, clock()):
            continue
        for lg, url in urls.items():
            origin = source + '/' + lg
            try:
                raw = fetch(url)
                t = clock()
                if raw is None:
                    log(db, t, origin, 'sin archivo (404)')
                    continue
                rows = football_data(raw, t) if source == 'FD' else open_matchday(raw, lg, t)
                n = save(db, rows, clock())
                log(db, t, origin, f'{n} líneas nuevas')
            except Exception as exc:
                ok = False
                log(db, clock(), origin, 'error ' + type(exc).__name__)
    return ok


def capture(db):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', headless=True, chromium_sandbox=True)
        try:
            page = browser.new_page(accept_downloads=True, service_workers='block',
                                    java_script_enabled=False)
            page.set_default_timeout(30000)
            def restrict(route):
                req = route.request
                if req.is_navigation_request() and not req.redirected_from and allowed(req.url):
                    route.continue_()
                else:
                    route.abort()
            page.route('**/*', restrict)
            return run(db, lambda url: download(page, url))
        finally:
            browser.close()


def show(db):
    t = now()
    print('Partidos pendientes con precios completos por origen a', iso(t))
    for source, in db.execute('SELECT DISTINCT fuente FROM cuotas ORDER BY fuente'):
        print(source, '   Liga    1X2   Goles   Corners   Amarillas')
        for lg, counts in coverage(db, t, source).items():
            print(f'     {lg:>5}  ' + ''.join(f'{x:8d}' if x else '       -' for x in counts))
    for when, origin, status in db.execute(
            'SELECT instante,origen,estado FROM actividad ORDER BY rowid DESC LIMIT 13'):
        print(when, origin, status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['capturar', 'estado', 'importar'])
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(ROOT / 'cuotas.sqlite', timeout=30)
    ok = True
    try:
        prepare(db)
        if args.action in ('capturar', 'importar'):
            folder = ROOT / 'entrada'
            folder.mkdir(exist_ok=True)
            for path in folder.glob('*.csv'):
                try:
                    data = extra(path.read_text(encoding='utf-8-sig'), now())
                    n = save(db, data, now())
                    if n:
                        log(db, now(), 'local', f'{n} líneas importadas')
                except (OSError, ValueError, csv.Error) as exc:
                    ok = False
                    log(db, now(), 'local', 'error ' + type(exc).__name__)
        if args.action == 'capturar':
            try:
                ok = capture(db) and ok
            except Exception as exc:
                ok = False
                log(db, now(), 'Chrome', 'error ' + type(exc).__name__)
        show(db)
    finally:
        db.close()
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
