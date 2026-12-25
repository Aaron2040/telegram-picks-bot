"""Punto de entrada de la actualización programada."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--comprobar',action='store_true',help='Reproducir el corte del 22/12 sin publicar')
    mode.add_argument('--ensayo',action='store_true',help='Ejecutar el ciclo sin publicar ni avisar')
    mode.add_argument('--recuperar',action='store_true',help='Solo cuando hayan transcurrido seis horas')
    args=parser.parse_args()
    if args.comprobar:
        return subprocess.call([sys.executable,'-B',str(Path(__file__).with_name('auto') / 'generar.py'),'--comprobar'])
    from .auto.ciclo import cycle
    try:
        print(json.dumps(cycle(args.ensayo,args.recuperar),ensure_ascii=False))
    except Exception as e:
        if args.ensayo:raise
        print('Falló la actualización V2. Se conserva la entrega anterior.',type(e).__name__,file=sys.stderr)
        return 5
    return 0


if __name__=='__main__':
    sys.exit(main())
