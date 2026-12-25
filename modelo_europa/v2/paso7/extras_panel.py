"""Preparar solo los indicadores de posesión y bandas, sin volver a ajustar coeficientes de goles."""
from novedades import *
def enrich(ms=None):
    if ms is not None:
        prepare_seven(ms)
    snap=read(SNAP)
    panel=read(OUT/'panel_previo.json') if (OUT/'panel_previo.json').exists() else read(OUT/'panel.json')
    rows=read(OUT/'extras.json')
    full=snap['games']+snap['historial']
    for m in full:
        v=rows[m['key']]
        v.update({k:m[k] for k in ('liga','local','visita','fecha','jornada')})
    panel['extras']=rows
    def metrics(part,col):
        values=[(rows[m['key']][col]['previsto'], rows[m['key']][col]['real']) for m in part]
        scores=[(v,w) for v,w in values if w is not None and v is not None]
        if not scores:return {'n':0}
        x,y=np.array(scores).transpose(1,0,2)
        err=abs(x-y)
        exact=(np.floor(x+.5)==np.floor(y+.5))
        return dict(n=len(scores),mae=float(err.mean()),exactos=int(exact.sum()),acierto=float(exact.mean()))
    played=[m for m in full if m['real'] and m['jornada']>=2]
    groups={'Híbrido habitual':[m for m in snap['games'] if m.get('real')],
            'Desde J2':played,'Diciembre':[m for m in played if m['fecha']>=FINAL]}
    panel['extraStats']={}
    for key,games in groups.items():
        assert len(games)==panel['comparacion'][key]['n']
        panel['extraStats'][key]={c:metrics(games,c) for c in ('posesion','bandas')}
    panel['extrasCoverage']={c:dict(reales=sum(bool(x[c]['real']) for x in rows.values()),
        previos=sum(bool(x[c]['previsto']) for x in rows.values()),proximos=sum(bool(rows[g['key']][c]['previsto']) for g in full if not g['real']),
        recientes=sum(bool(rows[g['key']][c]['real']) for g in groups['Híbrido habitual'])) for c in ('posesion','bandas')}
    print(panel['extrasCoverage'],panel['extraStats']['Desde J2'])
    write('panel.json',panel)
if __name__=='__main__':enrich(matches())
