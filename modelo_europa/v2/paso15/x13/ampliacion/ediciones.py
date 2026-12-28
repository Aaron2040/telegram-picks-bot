from .fuentes import A,FOOT,HERE,digest
import json

def manifest():
    names=[p for p in A.iterdir() if p.suffix in ('.zip','.parquet')]
    files={p.name:digest(p) for p in sorted(names)}
    with (HERE/'ediciones.json').open('x',encoding='utf8') as fp:
        json.dump(dict(soccer='https://huggingface.co/datasets/eatpizzanot/soccer-dataset/tree/f0cbe86bee3f28cc4b803f735a5287968741c471',
               footy='https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10',
               sha256=files),fp,indent=2)
        fp.write('\n')

if __name__=='__main__':manifest()
