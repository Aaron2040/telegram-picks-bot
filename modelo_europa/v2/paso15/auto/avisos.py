"""Aviso sanitario sin datos de partidos, rutas, excepciones ni credenciales."""
import json
import os
import urllib.request
from pathlib import Path
from datetime import datetime,timezone
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[4]
QUEUE=Path(__file__).resolve().parent.parent/'privado/avisos_v2'


def api(token,method,params):
    url='https://api.telegram.org/bot'+token+'/'+method
    req=urllib.request.Request(url,json.dumps(params).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=12) as response:
        result=json.load(response)
    if not result.get('ok'):raise RuntimeError('Rechazo de Telegram')
    return result['result']


def send(text):
    from dotenv import dotenv_values
    env=dotenv_values(ROOT/'.env')
    token=env.get('TELEGRAM_TOKEN')
    admin=int(env.get('ADMIN_CHAT_ID') or 0)
    if not token or admin<=0:raise ValueError('Configuración privada inválida')
    chat=api(token,'getChat',{'chat_id':admin})
    if chat.get('type')!='private' or chat.get('id')!=admin:
        raise ValueError('No se validó el chat privado')
    api(token,'sendMessage',{'chat_id':admin,'text':text,'protect_content':True})


def notify(stage):
    timestamp=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    text=f'LuckyGuy | Actualización V2 interrumpida el {timestamp}. Falló la etapa de {stage}. Se conserva la última entrega válida. Revisa el registro local del proceso.'
    try:
        send(text)
    except Exception:
        QUEUE.mkdir(parents=True,exist_ok=True)
        (QUEUE/(uuid4().hex+'.txt')).write_text(text,encoding='utf8')
        return False
    return True


def retry():
    for p in sorted(QUEUE.glob('*.txt')):
        try:
            send(p.read_text(encoding='utf8'))
            p.rename(p.with_suffix('.enviado'))
        except Exception:
            break


if __name__=='__main__':
    notify('inicio del proceso')
