"""Obtiene solo los seis calendarios de desarrollo bajo CC0."""
from pathlib import Path
from urllib.request import urlopen, Request

CACHE = Path(__file__).resolve().parents[1] / 'revision_local' / 'uefa'
BASE = 'https://raw.githubusercontent.com/openfootball/champions-league/master/'


def fetch():
    CACHE.mkdir(parents=True, exist_ok=True)
    for year in ('2023-24', '2024-25'):
        for comp in ('cl','el','conf'):
            dest = CACHE / f'{year}-{comp}.txt'
            if not dest.exists():
                req = Request(f'{BASE}{year}/{comp}.txt', headers={'User-Agent':'X1-coverage-research'})
                with urlopen(req,timeout=25) as fd:
                    data = fd.read()
                if len(data)<5000 or b'<html' in data.lower():
                    raise ValueError('Archivo de calendario incorrecto')
                dest.write_bytes(data)


if __name__=='__main__':
    fetch()
