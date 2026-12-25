"""Private LuckyGuy welcome for signed Mini App sessions with a channel invitation."""
import asyncio
import concurrent.futures
import hmac
import json
import re
import secrets
import sqlite3
import time
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from telegram import Bot
from telegram.error import TelegramError
from handlers import lucky, trials
from utils.lucky import VIDEOS, REGIONS as ORIGINAL_REGIONS, video_path
from utils.trial_text import TRIAL, TRY
from utils.lucky_community import COMMUNITY
from utils.lucky_text import TEXT
from utils import intro_once
from utils.lucky import PREFERRED

ROOT = Path(__file__).resolve().parents[1]
REGIONS = dict(ORIGINAL_REGIONS)
def include_residences(codes):
    # Permit newly covered countries without removing existing user preferences.
    countries=json.loads((ROOT/"data/lucky_countries.json").read_text(encoding="utf8"))
    REGIONS.update({code:countries[code] for code in codes if code not in REGIONS})

DB = ROOT/"picks_bot.db"
pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
offers = {}

def language(saved, telegram):
    if saved in VIDEOS:
        return saved
    code = (telegram or "").lower().replace("_","-")
    base = code.split("-")[0]
    if code == "pt-br":
        return "pt-BR"
    return "fil" if base=="tl" else base if base in VIDEOS else "en"

# Only suggest a voice when there is a matching video. Never use the
# catalogue filter or inferred country to change the user's residence.
IP_LANG={**PREFERRED,**dict.fromkeys("AT LI".split(),"de"),"BE":"nl","LU":"fr",
         "MT":"en","SG":"en","MO":"zh","LB":"ar","CY":"el","KZ":"ru",
         "US":"en","CN":"zh","ZA":"en","PK":"en","EG":"ar","SA":"ar",
         "JO":"ar","MA":"ar","DZ":"ar","QA":"ar","KW":"ar","OM":"ar",
         "CH":"de","MD":"ro","BY":"ru","AD":"es","SM":"it","MC":"fr"}
def trial_end(uid):
    with closing(sqlite3.connect(DB)) as db:
        trial=db.execute("SELECT expires FROM trials WHERE uid=?", (uid,)).fetchone()
    return trial[0] if trial else 0

def show_gift_video(uid,entry,end):
    # A view or a free exit is not a redemption. Expired trials still count.
    return not end and intro_once.editable(uid,entry)

async def community_state(uid,token):
    """Read current chat membership independently of the trial and wallet."""
    if len(trials.CHATS)!=5 or lucky.GENERAL_CHANNEL_ID in trials.CHATS:
        return "unknown"
    async def lookup():
        async with Bot(token) as bot:
            return await asyncio.gather(*(bot.get_chat_member(chat,uid)
                                          for chat in trials.CHATS),return_exceptions=True)
    try:
        members=await asyncio.wait_for(lookup(),timeout=8)
    except (TelegramError,asyncio.TimeoutError):
        return "unknown"
    if any(getattr(m,"status",None) in trials.MEMBERS or
           (getattr(m,"status",None)=="restricted" and m.is_member) for m in members):
        return "member"
    if all(getattr(m,"status",None) in ("left","kicked") or
           (getattr(m,"status",None)=="restricted" and not m.is_member) for m in members):
        return "outside"
    return "unknown"

def describe(uid, entry, saved, telegram, ip_country):
    end=trial_end(uid)
    launch=show_gift_video(uid,entry,end)
    preferred=intro_once.preference(uid)
    if launch and intro_once.pending(uid,entry):
        lang=intro_once.choice(uid,entry) or IP_LANG.get(ip_country,language(None,telegram))
    else:
        lang=language(preferred or saved,telegram)
    return dict(launch=launch,language=lang,end=end,repeat=uid==trials.TEST,now=time.time())

def media_token(secret, key, country):
    raw=f"{int(time.time())+1200}/{key}/{country}/{secrets.token_hex(8)}"
    return "/media/"+raw+"/"+hmac.digest(secret,raw.encode(),"sha256").hex()

def stream(handler, secret, route):
    raw,mac=route.removeprefix("/media/").rsplit("/",1)
    if not hmac.compare_digest(hmac.digest(secret,raw.encode(),"sha256").hex(), mac):
        raise ValueError
    expiry,key,country,_=raw.split("/")
    if int(expiry)<time.time() or key not in VIDEOS or country not in {*REGIONS,'ZZ'}:
        raise ValueError
    path=video_path(key)
    if country not in lucky.FULL:
        path=path.parent/"intro"/path.name
    size=path.stat().st_size
    start,last=0,size-1
    header=handler.headers.get("Range")
    if header:
        m=re.fullmatch(r"bytes=(\d{0,16})-(\d{0,16})",header)
        if m and any(m.groups()):
            if m[1]:
                start=int(m[1])
                if m[2]:
                    last=min(last,int(m[2]))
            else:
                start=max(0,size-int(m[2]))
        else:
            start=size
        if start>last:
            handler.send_response(416)
            handler.send_header("Content-Range",f"bytes */{size}")
            handler.end_headers()
            return
    handler.send_response(206 if header else 200)
    if header:
        handler.send_header("Content-Range",f"bytes {start}-{last}/{size}")
    handler.send_header("Content-Type","video/mp4")
    handler.send_header("Cache-Control","private, no-store")
    handler.send_header("Accept-Ranges","bytes")
    left=last-start+1
    handler.send_header("Content-Length",str(left))
    handler.end_headers()
    if handler.command=="HEAD":
        return
    with path.open("rb") as src:
        src.seek(start)
        while left:
            chunk=src.read(min(left,131072))
            if not chunk:
                break
            handler.wfile.write(chunk)
            left-=len(chunk)

# database and trials use async resources. Keep them on one event loop,
# serializing duplicate confirmations in this server.
@lru_cache(maxsize=1)
def worker():
    return asyncio.new_event_loop()

def perform(*args):
    return worker().run_until_complete(action(*args))

async def action(uid, entry, route, secret, token, ip_country=None):
    parts=route.split("/")
    if len(parts) not in (3,4):
        raise ValueError
    op=parts[2]
    if op=="language" and len(parts)==4 and parts[3] in VIDEOS:
        intro_once.save(uid,parts[3])
        return {"ok":True}
    if route=="/welcome/video":
        if not show_gift_video(uid,entry,trial_end(uid)):
            raise ValueError
        country=ip_country if ip_country in REGIONS else "ZZ"
        return {"sources":{key:media_token(secret,key,country) for key in VIDEOS}}
    if route=="/welcome/seen":
        intro_once.consume(uid,entry)
        return {"ok":True}
    if op not in ("offer","claim"):
        raise ValueError
    end=await trials.expiry(uid)
    if end and end<=time.time() and uid!=trials.TEST:
        return {"used":True}
    if route=="/welcome/offer":
        ticket=secrets.token_hex(16)
        offers[uid]=(ticket,time.monotonic()+300)
        return dict(ticket=ticket,end=end if end>time.time() else 0)
    offer=offers.get(uid)
    if op!="claim" or not offer or len(parts)!=4 or not hmac.compare_digest(offer[0],parts[3]) or offer[1]<time.monotonic():
        raise ValueError
    del offers[uid]
    try:
        async with Bot(token) as bot:
            end,links=await trials.prepare(bot,uid)
    except (TelegramError,RuntimeError):
        return {"error":True}
    if not links:
        return {"used":True}
    return dict(end=end,link=links[0][1],now=time.time())
