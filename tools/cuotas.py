"""Cuotas prepartido opcionales para el panel privado. Nunca se usan al entrenar."""
import ctypes
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import re
import threading
import time
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

LEAGUES={'Premier League':39,'LaLiga':140,'Serie A':135,'Bundesliga':78,'Ligue 1':61,
         'Eredivisie':88,'Primeira Liga':94,'Bélgica':144,'Süper Lig':203,'Superliga':119}
PRIORITY=['bet365','betano','betsson','williamhill','betfair','bwin','draftkings','fanduel','betmgm',
          'unibet','betway','pinnacle','stake','codere','1xbet','betcris','coolbet']
STORE=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'LuckyGuy'/'api-football.dpapi'
_CACHE={}
_LOCK=threading.Lock()


class ServiceError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def protect(blob,encode):
    # DPAPI ligado a la sesión de Windows del usuario que ejecuta el servidor.
    class Blob(ctypes.Structure):
        _fields_=[('length',ctypes.c_uint32),('ptr',ctypes.c_void_p)]
    buf=ctypes.create_string_buffer(blob)
    src=Blob(len(blob),ctypes.addressof(buf));dst=Blob()
    method=ctypes.windll.crypt32.CryptProtectData if encode else ctypes.windll.crypt32.CryptUnprotectData
    if not method(ctypes.byref(src),None,None,None,None,1,ctypes.byref(dst)):
        raise ServiceError('config')
    try:
        return ctypes.string_at(dst.ptr,dst.length)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(dst.ptr))


def configured():
    return bool(os.getenv('API_FOOTBALL_KEY') or STORE.is_file())


def secret():
    if os.getenv('API_FOOTBALL_KEY'):return os.environ['API_FOOTBALL_KEY']
    if not STORE.is_file():raise ServiceError('config')
    return protect(STORE.read_bytes(),False).decode('ascii')


def request(endpoint,key,**params):
    url='https://v3.football.api-sports.io/'+endpoint+('?'+urlencode(params) if params else '')
    try:
        req=Request(url,headers={'x-apisports-key':key,'Accept':'application/json'})
        with build_opener(NoRedirect).open(req,timeout=5) as r:
            result=json.load(r)
    except HTTPError as ex:
        raise ServiceError('quota' if ex.code==429 else 'plan' if ex.code in (401,403) else 'network') from None
    except (ValueError,OSError):raise ServiceError('network') from None
    if result.get('errors'):
        err=str(result['errors']).lower()
        raise ServiceError('quota' if any(w in err for w in ['limit','quota','requests']) else 'plan')
    return result.get('response',[])


def norm(s):
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',s).lower())


def same(league,received,expected):
    from modelo_europa.fuentes_recientes import ALIAS
    code=dict(zip(LEAGUES,'ENG ESP ITA GER FRA NED POR BEL TUR DEN'.split()))[league]
    name=ALIAS.get(code,{}).get(received,received)
    return norm(name)==norm(expected)


def regions(books):
    return sorted({z for b in books for s in b['sites'] for z in s.get('zones',[])})


def allowed(books,zone):
    result={}
    for brand in books:
        for site in brand['sites']:
            if not site.get('url','').startswith('https://'):continue
            if site.get('zones') and zone not in site['zones']:continue
            result[norm(brand['name'])]=brand['name']
    return result


def match_fixture(g,year,records):
    hits=[]
    for rec in records:
        fx=rec['fixture']
        if fx['status']['short']!='NS':continue
        if int(rec['league']['id'])!=LEAGUES[g['liga']] or int(rec['league']['season'])!=year:continue
        if fx['date'][:10]!=g['fecha']:continue
        if all(same(g['liga'],rec['teams'][s]['name'],g[k]) for s,k in [('home','local'),('away','visita')]):
            hits.append(fx)
    if len(hits)!=1:raise ServiceError('noFixture')
    return hits[0]


def terms(event):
    # Solo resultados completos equivalentes. No sustituir por hándicaps o líneas asiáticas.
    kind=event['kind'];i=event['option']
    if kind=='both':
        return {'bothteamsscore','bothteamstoscore'},('no','yes')[i]
    if kind=='total':
        return {0:{'exactgoalsnumber','exacttotalgoals','totalgoalsexact','exactgoals'},
                3:{'exactcorners','exacttotalcorners'},1:{'exacttotalshots'}}.get(event['stat'],set()),str(i)
    names={'outcome':{'matchwinner','fulltimeresult','1x2'},'corners':{'corners1x2','mostcorners','cornerswinner'},
           'shots':{'mostshots','shotsonmatch1x2','totalshots1x2'}}
    return names.get(kind,set()),('home','draw','away')[i]


def quotes(bookmakers,available,events):
    prices=[{} for _ in events]
    for b in bookmakers:
        brand=norm(b['name'])
        if brand not in available:continue
        for bet in b['bets']:
            for i,ev in enumerate(events):
                names,value=terms(ev)
                if norm(bet['name']) not in names:continue
                for v in bet['values']:
                    if str(v['value']).lower().strip()!=value:continue
                    try:odd=Decimal(str(v['odd']))
                    except (InvalidOperation,KeyError):continue
                    if odd.is_finite() and 1<odd<=10000:
                        prices[i][brand]=dict(book=available[brand],price=format(odd,'.2f'))
    order=lambda b:(PRIORITY.index(b) if b in PRIORITY else len(PRIORITY),b)
    return [[row[b] for b in sorted(row,key=order)[:3]] for row in prices]


def cached(code,ttl,fetch):
    now=time.monotonic()
    if code in _CACHE and now-_CACHE[code][0]<ttl:return _CACHE[code][1]
    result=fetch()
    if len(_CACHE)>=256:_CACHE.pop(next(iter(_CACHE)))
    _CACHE[code]=(now,result)
    return result


def lookup(g,year,books,region,events):
    if not configured():return dict(status='config')
    try:
        zones=regions(books)
        if zones and region not in zones:raise ServiceError('region')
        avail=allowed(books,region)
        if not avail:raise ServiceError('region')
        league=LEAGUES[g['liga']]
        if g.get('real'):raise ServiceError('finished')
        with _LOCK:
            token=secret()
            records=cached(('matches',league,year),21600,lambda:request('fixtures',token,league=league,season=year))
            fx=match_fixture(g,year,records)
            if fx['timestamp']<=time.time():raise ServiceError('finished')
            fixture=int(fx['id'])
            data=cached(('odds',fixture),900,lambda:request('odds',token,fixture=fixture))
        matches=[r for r in data if int(r['fixture']['id'])==fixture and r['league']['id']==league]
        if len(matches)!=1:raise ServiceError('unavailable')
        item=matches[0]
        stamp=datetime.fromisoformat(item['update'].replace('Z','+00:00'))
        if stamp.tzinfo is None or not -300<time.time()-stamp.timestamp()<21600:raise ServiceError('stale')
        rows=quotes(item['bookmakers'],avail,events)
        return dict(status='ok' if any(rows) else 'unavailable',byEvent=rows,updated=stamp.astimezone(timezone.utc).isoformat())
    except ServiceError as e:return dict(status=str(e))
    except (KeyError,ValueError,TypeError,OSError,AttributeError,IndexError):return dict(status='network')


def configure():
    import getpass
    import sys
    if not sys.stdin.isatty():raise ServiceError('terminal')
    print('LuckyGuy | API-Football directa (cuotas opcionales)')
    print('Account > My Access. La clave se guarda protegida por Windows para este usuario.')
    key=getpass.getpass('Clave de API-Football (entrada oculta): ').strip()
    if not key or not key.isascii() or not key.isalnum():raise ServiceError('key')
    status=request('status',key)
    if not status or not status.get('subscription',{}).get('active'):raise ServiceError('plan')
    now=datetime.now(timezone.utc)
    year=now.year-int(now.month<7)
    if not request('fixtures',key,league=39,season=year):raise ServiceError('plan')
    STORE.parent.mkdir(parents=True,exist_ok=True)
    tmp=STORE.with_suffix('.new')
    tmp.write_bytes(protect(key.encode('ascii'),True))
    if protect(tmp.read_bytes(),False)!=key.encode('ascii'):raise ServiceError('config')
    tmp.replace(STORE)
    print('Clave guardada. Reabre la Mini App. La disponibilidad de cuotas depende del partido y del mercado.')


if __name__=='__main__':
    try:configure()
    except (ServiceError,OSError,ValueError,EOFError,KeyboardInterrupt) as e:
        messages={'plan':'Revisa la clave y si tu plan incluye la temporada actual.',
                  'network':'No se pudo contactar con API-Football.','quota':'Se alcanzó el límite de consultas.',
                  'key':'El formato de la clave no es válido.'}
        print('No se cambió la configuración.',messages.get(str(e),'Comprueba tu acceso desde Windows.'))
        raise SystemExit(1)
