"""Localized welcome selector and personal card. No Telegram credentials go to the renderer."""
import json
import os
import subprocess
import unicodedata
from .lucky import ROOT, VIDEOS

OPEN = {
    "es":"Abrir Mini App","en":"Open Mini App","pt":"Abrir Mini App","pt-BR":"Abrir Mini App",
    "ar":"فتح التطبيق المصغر","cs":"Otevřít miniaplikaci","zh":"打开小程序","da":"Åbn miniappen",
    "sk":"Otvoriť miniaplikáciu","fil":"Buksan ang Mini App","fr":"Ouvrir la mini-app",
    "de":"Mini-App öffnen","el":"Άνοιγμα Mini App","hi":"मिनी ऐप खोलें","it":"Apri Mini App",
    "ja":"ミニアプリを開く","ko":"미니 앱 열기","nl":"Mini-app openen","pl":"Otwórz miniaplikację",
    "ro":"Deschide miniaplicația","ru":"Открыть мини-приложение","sv":"Öppna miniappen","tr":"Mini uygulamayı aç",
}

CHANGE = {
    "es":"Cambiar idioma","en":"Change language","pt":"Alterar idioma","pt-BR":"Alterar idioma",
    "ar":"تغيير اللغة","cs":"Změnit jazyk","zh":"切换语言","da":"Skift sprog",
    "sk":"Zmeniť jazyk","fil":"Palitan ang wika","fr":"Changer de langue",
    "de":"Sprache ändern","el":"Αλλαγή γλώσσας","hi":"भाषा बदलें","it":"Cambia lingua",
    "ja":"言語を変更","ko":"언어 변경","nl":"Taal wijzigen","pl":"Zmień język",
    "ro":"Schimbă limba","ru":"Изменить язык","sv":"Byt språk","tr":"Dili değiştir",
}

def display_name(user):
    def field(key):
        text=unicodedata.normalize("NFC",getattr(user,key,None) or "")
        text=" ".join(text.split())
        return "".join(c for c in text if not unicodedata.category(c).startswith("C") or c in "\u200c\u200d").strip()
    alias=field("username")
    if alias:
        return "@"+alias
    first,last=field("first_name"),field("last_name")
    if len(first)==len(last)==1 and first.isalpha() and last.isalpha():
        return first+last
    return " ".join(filter(None,(first,last))) or "LuckyGuy"

def render(user,key):
    data=dict(name=display_name(user),greeting=VIDEOS[key][2],lang=key)
    env={k:v for k,v in os.environ.items() if k.upper() in
         {"PATH","SYSTEMROOT","TEMP","TMP","WINDIR","HOME","USERPROFILE","LOCALAPPDATA","NODE_PATH","LANG"}}
    result=subprocess.run(["node",str(ROOT/"tools/welcome_card.cjs")],cwd=ROOT,env=env,
             input=json.dumps(data).encode(),capture_output=True,timeout=8,check=True,
             creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if not result.stdout.startswith(b"\xff\xd8"):
        raise ValueError("Invalid welcome card")
    return result.stdout
