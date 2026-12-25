from europa import *
import requests,concurrent.futures,datetime
KEYS=['totalShots','shotsOnTarget','wonCorners','foulsCommitted','yellowCards','redCards','offsides','blockedShots','saves','possessionPct']
def fill(r):
    path=DATA/('ficha_'+r['id']+'.json')
    if not path.exists():
        url='https://site.api.espn.com/apis/site/v2/sports/soccer/'+codes[r['liga']]+'/summary?event='+r['id']
        z=requests.get(url,timeout=18);z.raise_for_status()
        resp=z.json()
        t={x['team']['id']:{s['name']:s.get('displayValue') for s in x['statistics']} for x in resp['boxscore']['teams']}
        ids=r['ids']
        real={a['id']:int(a['score']) for a in resp['header']['competitions'][0]['competitors']}
        assert [real[j] for j in ids]==r['goles'] and set(t)==set(ids)
        stats=[[float(t[i][k].replace('%','')) if t[i].get(k) is not None else None for k in KEYS] for i in ids]
        path.write_text(json.dumps(dict(fuente=url,consulta=datetime.datetime.now(datetime.timezone.utc).isoformat(),respuesta=dict(ids=ids,goles=r['goles'],stats=stats))),encoding='utf8')
    info=read(path)['respuesta']
    assert r['ids']==info['ids'] and r['goles']==info['goles']
    r['stats']=info['stats'];r['complemento']='ESPN'
def run():
    d=read(OUT/'europa.json')
    missing=[x for v in d.values() for x in v['partidos'] if x['goles'] and x['stats'][0][0] is None]
    with concurrent.futures.ThreadPoolExecutor(3) as t:list(t.map(fill,missing))
    print('Completadas',len(missing),'Pendientes',sum(sum(i is None for ss in x['stats'] for i in ss) for x in missing))
    dump('europa_completa.json',d)
    dump('procedencia.json',[{k:v for k,v in read(f).items() if k!='respuesta'} for f in sorted(DATA.glob('*.json'))])
if __name__=='__main__':run()
