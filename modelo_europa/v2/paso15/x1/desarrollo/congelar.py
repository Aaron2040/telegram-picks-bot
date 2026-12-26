"""Fijar o verificar la entrega de desarrollo sin puntuar temporadas nuevas."""
import argparse
from datetime import datetime, timezone
from .entrenar import DEFAULT, FROZEN, HERE, MODELS, digest, json, sha256

FILES = [n+'.json' for n in (*MODELS,'ajuste')]
SCRIPTS = ['PROTOCOLO.md','datos.py','calendario.py','cobertura.py','modelo.py',
           'entrenar.py','congelar.py']
MANIFEST = FROZEN/'congelacion.json'


def sha(path):
    return sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def locked():
    return {p.name:sha(p) for p in [*(HERE/s for s in SCRIPTS),
                                    *(FROZEN/f for f in FILES),FROZEN.parent/'fase0b/cobertura.json']}


def verify():
    audit = json.loads(MANIFEST.read_bytes())
    if locked()!=audit['sha256_lf']:
        raise ValueError('La entrega no coincide con las huellas')
    for name in MODELS:
        doc = json.loads((FROZEN/(name+'.json')).read_bytes())
        if doc['modelo']!=name or any(digest(m)!=k for k,m in doc['componentes'].items()):
            raise ValueError('Componente no válido')
        if doc['reglas']['protocolo_sha256']!=audit['sha256_lf']['PROTOCOLO.md']:
            raise ValueError('Protocolo distinto')
    return audit


def freeze():
    if MANIFEST.exists() or any((FROZEN/f).exists() for f in FILES):
        raise FileExistsError('La congelación es de una sola escritura')
    files = {name:(DEFAULT/name).read_bytes() for name in FILES}
    FROZEN.mkdir(exist_ok=True,parents=True)
    for name,blob in files.items():
        with (FROZEN/name).open('xb') as file:
            file.write(blob)
    with MANIFEST.open('x',encoding='utf8',newline='\n') as f:
        json.dump(dict(utc=datetime.now(timezone.utc).isoformat(),estado='desarrollo congelado',
                       temporadas=['2023/24','2024/25'],sha256_lf=locked()),f,indent=2,ensure_ascii=False)
        f.write('\n')
    verify()


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--congelar',action='store_true')
    if p.parse_args().congelar:
        freeze()
    print(verify()['estado'])
