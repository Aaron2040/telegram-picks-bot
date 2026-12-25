"""Lectura de una revisión inmutable de Open Matchday. Solo archivos locales privados."""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import uuid

HERE = Path(__file__).resolve().parent
PRIVATE = HERE/'privado'
REPO = 'oladeeayo/open-matchday'
FOLDER = 'data/ENG_1_premier-league/'
OM = 'Open Matchday'
FD = 'Football-Data'


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def get(url):
    with urlopen(Request(url, headers={'User-Agent': 'LuckyGuy-Research/2.0'}), timeout=35) as response:
        raw = response.read(40_000_000)
    if len(raw) >= 40_000_000:
        raise ValueError('Fichero de tamaño inesperado')
    return raw


def archive(provider, origin, data, revision=None, publication=None):
    saved = utc()
    parent = PRIVATE/'fuentes'
    parent.mkdir(parents=True, exist_ok=True)
    batch = saved[:19].replace(':', '')+'-'+uuid.uuid4().hex
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        p = Path(tmp)/'lectura'
        p.mkdir()
        for name, raw in data.items():
            (p/name).write_bytes(raw)
        meta = dict(lote=batch, fuente=provider, origen=origin, revision=revision,
                    capturado=saved, publicado=publication, sha256={k:sha(v) for k,v in data.items()})
        (p/'meta.json').write_text(json.dumps(meta, ensure_ascii=False), encoding='utf8')
        p.rename(parent/batch)
    return parent/batch


def premier():
    api = f'https://api.github.com/repos/{REPO}/commits/master'
    detail = json.loads(get(api))
    rev = detail['sha']
    if not re.fullmatch('[a-f0-9]{40}', rev):
        raise ValueError('Revisión no válida')
    origin = f'https://raw.githubusercontent.com/{REPO}/{rev}/{FOLDER}'
    raw = {name:get(origin+name) for name in ['odds_fixtures_2627.csv', 'odds_markets_2627.csv']}
    return archive(OM, origin, raw, rev, detail['commit']['committer']['date'])


def manual(file):
    path = Path(file)
    if path.name.lower() != 'fixtures.csv':
        raise ValueError('Se requiere fixtures.csv de próximos partidos')
    return archive(FD, 'https://www.football-data.co.uk/matches.php', {'fixtures.csv': path.read_bytes()})
