"""Serve the private demo. An IP country is only a suggested catalog filter."""
from bisect import bisect_right
import gzip
from ipaddress import ip_address
from socket import AF_INET, AF_INET6, inet_pton
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl
import asyncio, hashlib, hmac, json, sqlite3, time
import threading
import sys
from contextlib import closing
from dotenv import dotenv_values

PUBLIC = Path(__file__).resolve().parents[1]/"webapp"/"wallet"
ASSETS = {"/":"index.html","/wallet.js":"wallet.js","/wallet.css":"wallet.css"}
ASSETS["/flags.css"]="flags.css"
ASSETS["/lucky-ball.jpg"]="lucky-ball.jpg"
ROOT=PUBLIC.parents[1]
sys.path.insert(0,str(ROOT))
from tools import mini_welcome,mini_directory,admin_lab
from utils import intro_once
ASSETS.update({"/language.js":"language.js","/welcome.js":"welcome.js","/directory.js":"directory.js"})
ENV=dotenv_values(ROOT/".env")
SECRET=hmac.digest(b"WebAppData",ENV["TELEGRAM_TOKEN"].encode(),"sha256")
TESTERS={int(ENV.get(k) or 0) for k in ("TRIAL_TEST_USER_ID","ADMIN_CHAT_ID")} - {0}
TEST_ACCOUNT=int(ENV.get("TRIAL_TEST_USER_ID") or 0)
CATALOG=json.loads((PUBLIC/"catalog.json").read_text(encoding="utf8"))
NATIONAL=mini_directory.national(CATALOG)
mini_welcome.include_residences(NATIONAL)
DIRECTORY=mini_directory.language_asset(NATIONAL)

def load_country_index():
    # DB-IP Country Lite, CC BY 4.0, https://db-ip.com/db/download/ip-to-country-lite
    # Index the sorted CSV once at startup. No client IPs are cached or logged.
    index={4:([],[],[]),6:([],[],[])}
    try:
        with gzip.open(ROOT/"data/dbip-country-lite-2026-12.csv.gz","rt",encoding="ascii") as rows:
            for row in rows:
                start,end,code=row.strip().split(",")
                v6=":" in start
                family=AF_INET6 if v6 else AF_INET
                starts,ends,countries=index[6 if v6 else 4]
                starts.append(inet_pton(family,start))
                ends.append(inet_pton(family,end))
                countries.append(code)
    except (OSError,EOFError,ValueError):
        return {}
    return index

COUNTRIES=load_country_index()

def ip_country(forwarded):
    # This loopback service sits directly behind one ngrok hop. ngrok appends
    # the actual client address after any caller-supplied header values.
    try:
        address=ip_address(forwarded.rsplit(",",1)[-1].strip())
        address=getattr(address,"ipv4_mapped",None) or address
        if not address.is_global or address.is_multicast:
            return None
        starts,ends,codes=COUNTRIES[address.version]
        pos=bisect_right(starts,address.packed)-1
        if pos>=0 and address.packed<=ends[pos] and codes[pos]!="ZZ":
            return codes[pos]
    except (ValueError,KeyError):
        pass
    return None

def test_epoch(uid):
    """Only an explicitly reset demo account gets a fresh local wallet namespace."""
    if not uid or uid!=TEST_ACCOUNT or uid==int(ENV.get("ADMIN_CHAT_ID") or 0):
        return 0
    with closing(sqlite3.connect(mini_welcome.DB.as_uri()+"?mode=ro",uri=True)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='mini_test_reset'").fetchone():
            return 0
        row=db.execute("SELECT reset_at FROM mini_test_reset WHERE uid=?",(uid,)).fetchone()
        return row[0] if row else 0

def signed_user(raw):
    fields=dict(parse_qsl(raw,strict_parsing=True,max_num_fields=32))
    signature=fields.pop("hash")
    content="\n".join(f"{k}={v}" for k,v in sorted(fields.items()))
    if not hmac.compare_digest(signature,hmac.new(SECRET,content.encode(),hashlib.sha256).hexdigest()):
        raise ValueError
    if not -60 <= time.time()-int(fields["auth_date"]) <= 3600:
        raise ValueError
    user=json.loads(fields["user"])
    if not isinstance(user,dict) or type(user.get("id"))!=int or user["id"]<=0:
        raise ValueError
    entry=fields.get("start_param","")
    epoch=test_epoch(user["id"])
    if epoch and (int(fields["auth_date"])<epoch or not intro_once.eligible(user["id"],entry)):
        raise ValueError
    user["_wallet_epoch"]=epoch
    return user,entry

_memberships={}
_locks=[threading.Lock() for _ in range(64)]

def revision(uid):
    with closing(sqlite3.connect(mini_welcome.DB.as_uri()+"?mode=ro",uri=True,timeout=2)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='community_changes'").fetchone():
            return None
        row=db.execute("SELECT revision FROM community_changes WHERE uid=?",(uid,)).fetchone()
        return row[0] if row else 0

def membership(uid,*,fresh=False):
    # Cache only heartbeats. Opening a session or requesting private data always
    # checks Telegram. Bot events invalidate a cached result across processes.
    with _locks[uid%len(_locks)]:
        for attempt in range(2):
            version=revision(uid)
            cached=_memberships.get(uid)
            if not fresh and version is not None and cached and cached[0]==version and time.monotonic()<cached[1]:
                return cached[2]
            state=asyncio.run(mini_welcome.community_state(uid,ENV["TELEGRAM_TOKEN"]))
            if version!=revision(uid):
                continue
            if len(_memberships)>=4096:
                _memberships.clear()
            _memberships[uid]=(version,time.monotonic()+(20 if state=="member" else 4),state)
            return state
    return "unknown"

def preference(raw,ip=None):
    user,start=signed_user(raw)
    uid=user["id"]
    with closing(sqlite3.connect((ROOT/"picks_bot.db").as_uri()+"?mode=ro",uri=True)) as db:
        row=db.execute("SELECT country,language FROM users WHERE user_id=?",(uid,)).fetchone()
    region=((row and row[0]) or "").lower()
    wallet=f"demo:{uid}"
    if user["_wallet_epoch"]:
        wallet+=f':{user["_wallet_epoch"]}'
    data={"region":region if region in ("pe","es","mx") else "other","tester":uid in TESTERS,
            "scope":hmac.new(SECRET,wallet.encode(),hashlib.sha256).hexdigest()[:24]}
    country=region.upper().split("-")[0]
    saved=row[1] if row and country in mini_welcome.REGIONS else None
    data["language"]=mini_welcome.language(saved,user.get("language_code"))
    if uid in TESTERS or intro_once.eligible(uid,start):
        data["welcome"]=mini_welcome.describe(uid,start,saved,user.get("language_code"),ip)
        data["language"]=data["welcome"]["language"]
    if uid in TESTERS:
        data["ipCountry"]=ip
    return data

def session(raw,ip):
    data=preference(raw,ip)
    welcome=data.get("welcome",{})
    user,_=signed_user(raw)
    uid=user["id"]
    state=None
    if welcome.get("launch"):
        # The owner already belongs to the community without a trial.
        # Require a fresh Telegram check before showing the dashboard.
        if uid==int(ENV.get("ADMIN_CHAT_ID") or 0):
            state=membership(uid,fresh=True)
        if state!="member":
            return {"language":data["language"],"welcome":welcome,"tester":False}
        welcome["launch"]=False
    if state is None:
        state=membership(uid,fresh=True)
    data["membership"]=state
    if welcome:
        welcome.update(membership=state,now=time.time())
    if state!="member":
        return {k:data[k] for k in ("language","welcome","membership") if k in data}
    return data

class Preview(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        if self.path!="/session":
            return self.handle_post()
        # Keep only aggregate diagnostics for session startup, never initData,
        # IPs, account identifiers, invite tokens or request bodies.
        start=time.monotonic()
        self.session_result="failed"
        try:
            self.handle_post()
        except (ConnectionError,TimeoutError):
            self.session_result="interrupted"
        finally:
            print(time.strftime("%H:%M:%S"),"session",self.session_result,
                  round(time.monotonic()-start,2),flush=True)

    def handle_post(self):
        if self.path.startswith("/modelo/"):
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 0<length<=8192:
                    raise ValueError
                raw=self.rfile.read(length).decode()
                quote=None
                if self.path.startswith('/modelo/cuotas/') and raw.startswith('{'):
                    packet=json.loads(raw)
                    raw,quote=packet['init'],packet['capture']
                    if not isinstance(raw,str) or not isinstance(quote,dict):raise ValueError
                user,_=signed_user(raw)
                forwarded=self.headers.get_all("X-Forwarded-For") or [""]
                value=admin_lab.payload(self.path,user,int(ENV.get("ADMIN_CHAT_ID") or 0),
                                        catalog=NATIONAL,country=ip_country(forwarded[-1]) if self.path=="/modelo/datos" else None,quote=quote)
                body=json.dumps(value,ensure_ascii=False,separators=(",",":")).encode()
            except (ValueError,TypeError,KeyError,OverflowError,sqlite3.Error):
                return self.send_error(403)
            except (OSError,ImportError):
                return self.send_error(503)
            self.send_response(200)
            self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Cache-Control","private, no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        national=self.path.startswith("/national/")
        region=self.path.split("/")[-1]
        available=NATIONAL if national else CATALOG
        if self.path not in ("/session","/panel/status") and not self.path.startswith("/welcome/") and not (self.path in ("/region/"+region,"/national/"+region) and region in available):
            return self.send_error(404)
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<=length<=8192:
                raise ValueError
            raw=self.rfile.read(length).decode()
            forwarded=self.headers.get_all("X-Forwarded-For") or [""]
            if self.path=="/session":
                payload=session(raw,ip_country(forwarded[-1]))
            elif self.path=="/panel/status":
                user,_=signed_user(raw)
                payload={"membership":membership(user["id"]),"now":time.time()}
            elif self.path.startswith("/welcome/"):
                user,entry=signed_user(raw)
                if getattr(self.server,"local_preview",False) or (
                    user["id"] not in TESTERS and not intro_once.eligible(user["id"],entry)
                ):
                    raise ValueError
                if self.path=="/welcome/membership":
                    payload={"membership":membership(user["id"],fresh=True)}
                else:
                    payload=mini_welcome.pool.submit(mini_welcome.perform,user["id"],entry,self.path,
                                                       SECRET,ENV["TELEGRAM_TOKEN"],ip_country(forwarded[-1])).result(timeout=60)
            else:
                # Local preview runs on a separate loopback-only server, never the tunnel.
                if not getattr(self.server,"local_preview",False):
                    uid=signed_user(raw)[0]["id"]
                    if uid not in TESTERS or membership(uid,fresh=True)!="member":
                        raise ValueError
                payload=available[region]
            body=json.dumps(payload).encode()
        except (KeyError,ValueError,TypeError,OverflowError,sqlite3.Error):
            if self.path=="/session":
                self.session_result="rejected"
            return self.send_error(403)
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        if self.path=="/session":
            self.session_result="sent"

    def do_HEAD(self):
        if self.path.startswith("/media/"):
            return self.do_GET()
        self.send_error(404)

    def do_GET(self):
        if self.path.startswith("/media/"):
            try:
                return mini_welcome.stream(self,SECRET,self.path)
            except (ConnectionError,TimeoutError):
                return
            except (ValueError,KeyError,FileNotFoundError):
                return self.send_error(403)
        target=urlsplit(self.path)
        path=target.path
        if path=="/" and ("tgWebAppStartParam","modelo") in parse_qsl(target.query):
            path="/modelo"
        asset=ASSETS.get(path) or admin_lab.ASSETS.get(path)
        if not asset:
            return self.send_error(404)
        parent=admin_lab.UI if path in admin_lab.ASSETS else PUBLIC
        body=DIRECTORY if asset=="directory.js" else (parent/asset).read_bytes()
        self.send_response(200)
        kind={"js":"application/javascript","css":"text/css","html":"text/html","jpg":"image/jpeg","png":"image/png","webp":"image/webp","svg":"image/svg+xml"}[asset.split(".")[-1]]
        self.send_header("Content-Type",kind if kind.startswith("image/") else kind+"; charset=utf-8")
        self.send_header("Cache-Control","public, max-age=86400" if kind.startswith("image/") else "no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--local",action="store_true")
    local=parser.parse_args().local
    admin_lab.auto_update=not local
    server=ThreadingHTTPServer(("127.0.0.1",8768 if local else 8767),Preview)
    server.local_preview=local
    if admin_lab.auto_update:
        import threading
        threading.Thread(target=admin_lab.watch_lineups,daemon=True).start()
        from modelo_europa.v2.paso15 import cierre
        threading.Thread(target=cierre.watch,name='precios-previos',daemon=True).start()
    server.serve_forever()

