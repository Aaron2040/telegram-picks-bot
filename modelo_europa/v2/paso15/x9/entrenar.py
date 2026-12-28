"""Ajuste sobre HU de desarrollo. No se carga el archivo de evaluación."""
from datetime import date, datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch
import numpy as np
from ..x6 import cobertura
from ..x7 import ajustar
from .modelo import fit

HERE=Path(__file__).resolve().parent
MOD=Path(os.getenv('X9_ROOT', HERE.parents[3]))/'modelo_europa'
PATH=HERE/'parametros.json'


def code():
    return {p:sha256((HERE/p).read_text(encoding='utf8').encode()).hexdigest()
            for p in ('PROTOCOLO.md','modelo.py','entrenar.py')}


def verify(rows):
    if not rows or any(not date(2024,7,1).toordinal()<=day<date(2025,7,1).toordinal()
                       for day,*_ in rows):
        raise ValueError('Prohibido entrenar con otra campaña')
    old=json.loads((ajustar.HERE/'ajuste.json').read_bytes())
    if ajustar.fingerprint(rows)!=old['huella_muestra']:
        raise ValueError('No coincide con el conjunto histórico preexistente de X7')


def main():
    if PATH.exists():
        raise FileExistsError('Receta ya congelada')
    path=MOD/'v2/paso15/historico_unificado/privado/historial.sqlite'
    with patch.object(cobertura,'DB',path):
        rows=ajustar.training()
    verify(rows)
    mu=np.asarray([r[2] for r in rows],float)
    y=np.asarray([r[3] for r in rows],float)
    model=fit(mu,y)
    result=dict(version='X9.1',n=len(rows),fechas=len(set(r[0] for r in rows)),
                muestra=ajustar.fingerprint(rows),codigo=code(),modelo=model,
                utc=datetime.now(timezone.utc).isoformat())
    with PATH.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write('\n')
    print(len(rows),model)


if __name__=='__main__':
    main()
