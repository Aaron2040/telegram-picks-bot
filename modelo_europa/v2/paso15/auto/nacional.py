"""Ejecuta la generación auxiliar en la copia temporal, con la selección ya fijada."""
import sys
import json
from pathlib import Path


def run():
    mod=Path(sys.argv[1]).resolve()
    if mod!=Path.cwd()/'modelo_europa' or mod==Path(__file__).resolve().parents[3]:
        raise ValueError('Solo se permite una copia de trabajo')
    sys.path.insert(0,str(mod))
    sys.argv[:]=[str(mod/'actual.py'),'--local']
    import actual
    fixed=json.loads(actual.OUT.read_bytes())['ajuste_marcador']
    if not fixed['goles'] or not fixed['estadisticas']:
        raise ValueError('Falta selección de referencia')
    actual.build(fixed=fixed)


if __name__=='__main__':
    run()
