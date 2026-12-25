"""Respuestas con el administrador ficticio del ensayo. Sin Telegram ni escrituras reales."""
from . import registro as r
from tools import admin_lab as lab
import tempfile,json,shutil
from . import cuotas
def main():
    tmp=r.MOD.parent/'tmp/phase15'
    tmp.mkdir(parents=True,exist_ok=True)
    lab.auto_update=False
    def get(key):return lab.payload('/modelo/'+key,{'id':12},12)
    allrows=get('datos')
    future=next(g for g in allrows['games'] if not g.get('real') and g['local']=='Aston Villa')
    past=next(g for g in allrows['games'] if g.get('real') and g['local']=='Chelsea' and g['visita']=='Aston Villa')
    selected=[future,past]
    mock={'suerte':get('suerte'),'datos':dict(allrows,games=selected,calendario=[])}
    for g in selected:
        for model in [g['v2'],g['hibrido']]:
            key='jugadores/'+model['key'];mock[key]=get(key)
            for num in [1,model['marcadores'][0]['escenario']]:
                key='escena/'+model['key']+'/'+str(num);mock[key]=get(key)
    path='cuotas/'+future['key']
    mock[path]=get(path)
    with tempfile.TemporaryDirectory() as d:
        p=r.Path(d)/'test.jsonl'
        with r.lock(r.REG):r.append(p,r.records())
        mock['capturada']=cuotas.serve(future,[],dict(book='Prueba privada',at=r.iso(r.now()),odds=[2,3.5,4.2]),path=p)
        assert len(mock['capturada']['capturas'])==len(mock[path]['capturas'])+1
    (tmp/'respuestas.json').write_text(json.dumps(mock,ensure_ascii=False),encoding='utf8')
    print('Verificación local',[(g['local'],g['visita'],g['fecha'],g['v2']['confianza']) for g in selected])
if __name__=='__main__':main()
