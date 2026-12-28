"""Auditoría independiente y posterior al cierre. DFL / Sportec, IDSSE 2022/23.
No genera entradas ni se importa en el modelo."""
import re, urllib.request as u
import xml.etree.ElementTree as ET
from .sb import HERE,np,ensure
from ..x14.contexto import dump
from concurrent.futures import ThreadPoolExecutor

def url(s,id):
    return ('https://huggingface.co/datasets/pysport/idsse-data/resolve/main/DFL_'+
        s+'_DFL-COM-000001_DFL-MAT-'+id+'.xml')

def measure(id):
    info=ET.fromstring(u.urlopen(url('02_01_matchinformation',id),timeout=20).read())
    teams=[info.find('.//General').get(side+'TeamId') for side in ('Home','Guest')]
    players={q.get('PersonId') for q in info.findall('.//Player') if q.get('PlayingPosition') not in (None,'TW')}
    paths={}
    ball=np.full((200000,2),np.nan)
    visible=np.zeros(len(ball),bool)
    pattern=re.compile(rb'<Frame N="(\d+)" [^>]*?X="([^"]+)" Y="([^"]+)"([^>]*)/>')
    # Procesamiento en memoria, conservar un fotograma de cada cinco.
    with u.urlopen(url('04_03_positions_raw_observed',id),timeout=60) as src:
        prev=b''
        end=False
        who=None
        while buf:=src.read(2097152):
            lines=(prev+buf).split(b'\n')
            prev=lines.pop()
            for line in lines:
                if b'</PutDataRequest>' in line:end=True
                if b'<FrameSet ' in line:
                    fs=ET.fromstring(line.strip()[:-1]+b'/>')
                    team,p=fs.get('TeamId'),fs.get('PersonId')
                    who=paths.setdefault((team,p),np.full((len(ball),2),np.nan)) if team in teams and p in players else None
                    continue
                if who is None and b'BallStatus=' not in line:continue
                q=pattern.search(line)
                if not q:continue
                n=int(q[1])
                if n%5:continue
                if b'BallStatus=' in q[4]:
                    ball[n]=(float(q[2]),float(q[3]))
                    visible[n]=b'BallStatus="1"' in q[4]
                elif who is not None:who[n]=(float(q[2]),float(q[3]))
        ensure((end or b'</PutDataRequest>' in prev) and visible.sum()>10000,'Datos incompletos')
    result=[]
    for team in teams:
        windows=fast=used=0
        for (side,_),v in paths.items():
            if side!=team:continue
            far=(np.linalg.norm(v-ball,axis=1)>5)&visible
            idx=np.arange(0,len(ball)-25,25)
            valid=far[idx[:,None]+np.arange(0,26,5)].all(axis=1)
            speed=np.linalg.norm(v[idx+25]-v[idx],axis=1)
            windows+=int(valid.sum())
            fast+=int(np.sum(valid&(speed>=4.0)))
            used+=int(valid.any())
        ensure(windows>0 and used>=9,'Cobertura insuficiente')
        result.append(dict(partido=id,lado=teams.index(team),jugadores=used,segundos_jugador=windows,
            desplazamientos_4m=fast,proporcion=fast/windows))
    return result
if __name__=='__main__':
    with ThreadPoolExecutor(2) as ex:
        result=sum(ex.map(measure,['J03WMX','J03WN1']),[])
    print(result)
    dump(HERE/'movimiento.csv',result)
