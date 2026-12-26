"""Publicar exclusivamente SELLADOS.md y SELLADOS.csv desde las previsiones privadas de este equipo."""
import argparse
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from . import corte_sellados as corte, registro as r

ROOT = r.MOD.parent
TABLE = corte.REPORT.relative_to(ROOT).as_posix()
DETAIL = TABLE[:-2]+'csv'
REF = 'refs/heads/x5-especialistas'
URL = 'https://github.com/Aaron2040/telegram-picks-bot.git'
LOG = r.REG.parent / 'publicacion_sellados.log'


def git(*args, cwd=ROOT, data=None, index=None):
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='never')
    for key in ('GIT_INDEX_FILE', 'GIT_DIR', 'GIT_WORK_TREE'):
        env.pop(key, None)
    if index:
        env['GIT_INDEX_FILE'] = str(index)
    proc = subprocess.run(['git', '-c', 'credential.interactive=false', *args],
                          input=data, capture_output=True, cwd=cwd, env=env, timeout=100)
    if proc.returncode:
        # No volcar credenciales, URLs ni el contenido de archivos al registro.
        raise RuntimeError(f'git {args[0]} (código {proc.returncode})')
    return proc.stdout.decode('utf8').rstrip('\n')


def body(text):
    return re.sub(r'^Corte del \d{2}/\d{2}/\d{4} a las \d{2}:\d{2} UTC\. ',
                  '', text.replace('\r\n', '\n').rstrip(), flags=re.M)


def coverage(text):
    totals = re.findall(r'\*\*(\d+) partidos finalizados\*\*', text)
    rows = re.findall(r'^\| (V2|R1\.1|M1|X5\.1) \| (\d+) \|', text, flags=re.M)
    corte.check(len(totals) == 1 and [n for n, _ in rows] == list(corte.MODELS) * 2,
                'Formato de tabla inesperado')
    return [int(totals[0]), *(int(n) for _, n in rows)]


def candidate(parent, text, cwd, detail=None):
    # No leer el archivo de trabajo ni el índice del usuario para construir el commit.
    with TemporaryDirectory() as tmp:
        index = Path(tmp) / 'index'
        git('read-tree', parent, index=index, cwd=cwd)
        blob = git('hash-object', '-w', '--stdin', data=text.encode('utf8'), cwd=cwd)
        git('update-index', '--add', '--cacheinfo', f'100644,{blob},{TABLE}', index=index, cwd=cwd)
        if detail is not None:
            blob = git('hash-object','-w','--stdin',data=detail.encode('utf8'),cwd=cwd)
            git('update-index','--add','--cacheinfo',f'100644,{blob},{DETAIL}',index=index,cwd=cwd)
        tree = git('write-tree', index=index, cwd=cwd)
    changed = git('diff-tree', '--no-renames', '--name-only', '-r', parent, tree, cwd=cwd)
    corte.check(changed and set(changed.splitlines()) <= ({TABLE, DETAIL} if detail is not None else {TABLE}), 'El cambio no se limita a la tabla')
    return git('commit-tree', tree, '-p', parent, '-m',
               f'Actualizar seguimiento de {coverage(text)[0]} partidos finalizados', cwd=cwd)


def validate_csv(old, text):
    from .diario import FIELDS
    import csv, io
    def index(s):
        reader=csv.DictReader(io.StringIO(s))
        corte.check(tuple(reader.fieldnames)==FIELDS, 'Cabecera incorrecta')
        rows={}
        for row in reader:
            key=tuple(row[k] for k in FIELDS[:7])
            corte.check(key not in rows and len(row)==len(FIELDS),'Fila de seguimiento inválida')
            rows[key]=row
        return rows
    new=index(text)
    for key,row in index(old).items():
        corte.check(key in new and all(new[key][k]==v for k,v in row.items()
            if k not in ('resultado','muestra')), 'La previsión publicada cambiaría')
        corte.check(not row['resultado'] or new[key]['resultado'],'Desapareció un final')


def publish(text, dry=False, cwd=ROOT, url=URL, detail=None):
    for args in [('origin',), ('--push', '--all', 'origin')]:
        corte.check(git('remote', 'get-url', *args, cwd=cwd) == url, 'Origen inesperado')
    remote = git('ls-remote', '--exit-code', 'origin', REF, cwd=cwd)
    parent, ref = remote.split()
    corte.check(ref == REF, 'Rama inesperada')
    git('fetch', '--no-tags', '--no-write-fetch-head', 'origin', REF, cwd=cwd)
    old = git('show', f'{parent}:{TABLE}', cwd=cwd)
    counts = coverage(text)
    corte.check(all(a >= b for a, b in zip(counts, coverage(old))),
                'Retroceso de cobertura. Revisar antes de publicar')
    if detail is not None and git('ls-tree','--name-only',parent,'--',DETAIL,cwd=cwd):
        prior=git('show',f'{parent}:{DETAIL}',cwd=cwd)
        validate_csv(prior,detail)
        if detail.rstrip()==prior.rstrip():detail=None
    if body(text) == body(old) and detail is None:
        return f'Sin cambios ({counts[0]} finales)'
    if dry:
        return f'Ensayo con cambios ({counts[0]} finales)'
    rev = candidate(parent, text, cwd, detail) if detail is not None else candidate(parent, text, cwd)
    # Un único refspec, sin force. Si alguien publicó mientras tanto, reintentar en el próximo turno.
    git('push', '--no-follow-tags', 'origin', f'{rev}:{REF}', cwd=cwd)
    check = git('ls-remote', '--exit-code', 'origin', REF, cwd=cwd)
    corte.check(check.split()[0] == rev, 'Comprobar rama remota')
    status = f'Publicado {rev} ({counts[0]} finales)'
    # Solo avanzar la copia local si sigue en el mismo padre y no hay cambios preparados.
    if (git('rev-parse', '--abbrev-ref', 'HEAD', cwd=cwd) == REF.split('/')[-1]
            and git('rev-parse', 'HEAD', cwd=cwd) == parent
            and not git('diff', '--cached', '--name-only', cwd=cwd)
            and not git('status', '--porcelain', '--', TABLE, DETAIL, cwd=cwd)):
        git('merge', '--ff-only', rev, cwd=cwd)
        return status
    return status + '. Copia de trabajo preservada sin avanzar'


def log(message):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open('a', encoding='utf8') as stream:
        print(r.iso(r.now()), message, file=stream)
    print(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ensayo', action='store_true')
    args = parser.parse_args()
    try:
        with r.lock(LOG):
            from . import diario
            items=diario.capture(not args.ensayo)
            text = corte.generate(refresh=False, save_cache=not args.ensayo)
            detail=diario.table(items,corte.read(corte.CACHE) if corte.CACHE.exists() else {})
            log(publish(text, args.ensayo, detail=detail))
            if not args.ensayo:
                diario.success(diario.HEALTH,r.now())
    except Exception as exc:
        detail = str(exc) if type(exc) is RuntimeError and str(exc).startswith('git ') else type(exc).__name__
        log(f'Error en seguimiento ({detail}). Revisar con el comando manual.')
        raise


if __name__ == '__main__':
    main()
