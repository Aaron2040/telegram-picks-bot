"""Entrada sin ventana. Deja evidencia privada de la última ejecución."""
import os,sys,json,traceback
from pathlib import Path
from datetime import datetime,timezone

REPO=Path(__file__).resolve().parents[4]
ROOT=Path(sys.argv[1]).resolve()
if REPO==ROOT:raise RuntimeError('Separar fuente y ensayo')
os.environ.update(X13_ROOT=str(ROOT),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
sys.path.insert(0,str(REPO))
sys.path.append(str(ROOT/'modelo_europa/v2/paso15/privado/control-x73/lib'))
dest=REPO/'modelo_europa/v2/paso15/x13/privado/x13c'
def status(ok,error=None):
    now=datetime.now(timezone.utc).isoformat()
    temp=dest/('estado-'+str(os.getpid())+'.tmp')
    temp.write_text(json.dumps(dict(utc=now,ok=ok,error=error)),encoding='utf8')
    os.replace(temp,dest/'estado.json')

if __name__=='__main__':
    try:
        from modelo_europa.v2.paso15.x13c.seguimiento import run,HOME
        if HOME!=dest:raise RuntimeError('Directorio distinto')
        run()
        status(True)
    except Exception as exc:
        status(False,type(exc).__name__)
        with (dest/'error.log').open('a',encoding='utf8') as log:
            traceback.print_exc(file=log)
        raise
