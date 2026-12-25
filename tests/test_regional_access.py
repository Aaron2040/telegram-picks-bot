"""Access controls for the private Live Bets demo using synthetic Telegram sessions."""
import hashlib
import hmac
import json
import threading
import time
import unittest
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch
from tools import live_preview as live

def signed(uid, age=0, entry=None):
    fields=dict(user=json.dumps({"id":uid}), auth_date=str(int(time.time())-age))
    if entry:
        fields["start_param"]=entry
    data="\n".join(f"{k}={v}" for k,v in sorted(fields.items()))
    fields["hash"]=hmac.new(b"test",data.encode(),hashlib.sha256).hexdigest()
    return urlencode(fields).encode()

class TestRegional(unittest.TestCase):
    def test_stake_local_sites(self):
        sites = {code: [site["url"] for site in entries if site["name"] == "Stake"]
                 for code, entries in live.CATALOG.items()}
        self.assertEqual({code: urls for code, urls in sites.items() if urls}, {
            "PE": ["https://stake.pe/"],
            "IT": ["https://www.stake.it/"],
            "DK": ["https://stake.dk/"],
            "MX": ["https://stake.mx/"],
            "CO": ["https://stake.com.co/"],
            "AR-B": ["https://pba.stake.bet.ar/"],
            "AR-F": ["https://larioja.stake.bet.ar/"],
        })

    def test_ip_country(self):
        self.assertEqual(live.ip_country("190.40.0.1"),"PE")
        self.assertEqual(live.ip_country("2800:200::1"),"PE")
        self.assertEqual(live.ip_country("::ffff:190.40.0.1"),"PE")
        self.assertEqual(live.ip_country("190.40.0.1, 80.58.61.250"),"ES")
        for value in ("","not-an-ip","::1","127.0.0.1","190.40.0.1, 10.1.0.5"):
            self.assertIsNone(live.ip_country(value))
        with patch.object(live,"COUNTRIES",{}):
            self.assertIsNone(live.ip_country("190.40.0.1"))

    def test_access(self):
        check=self.enterContext(patch.object(live,"membership",return_value="member"))
        with patch.object(live,"SECRET",b"test"),patch.object(live,"TESTERS",{101}),live.ThreadingHTTPServer(("127.0.0.1",0),live.Preview) as server:
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            self.addCleanup(server.shutdown)
            base="http://127.0.0.1:"+str(server.server_port)
            def post(route,body):
                req=Request(base+route,data=body,headers={"X-Forwarded-For":"8.8.8.8, 190.40.0.1"})
                with urlopen(req,timeout=3) as reply:
                    return json.load(reply)
            try:
                self.assertTrue(post("/session",signed(101))["tester"])
                self.assertEqual(post("/session",signed(101))["ipCountry"],"PE")
                self.assertNotIn("ipCountry",post("/session",signed(102)))
                self.assertFalse(post("/session",signed(102))["tester"])
                self.assertEqual(len(post("/region/PE",signed(101))),39)
                self.assertEqual(len(post("/region/MX",signed(101))),7)
                for code,sites in live.CATALOG.items():
                    self.assertEqual(post("/region/"+code,signed(101)),sites)
                    self.assertEqual(len({site["url"] for site in sites}),len(sites))
                    self.assertTrue(all(site["url"].startswith("https://") for site in sites))
                for body in (b"",signed(102),signed(101,3700),signed(101)+b"&region=ES"):
                    with self.assertRaises(HTTPError) as error:
                        post("/region/PE",body)
                    self.assertEqual(error.exception.code,403)
                for state in ("outside","unknown"):
                    check.return_value=state
                    session=post("/session",signed(101))
                    self.assertNotIn("scope",session)
                    self.assertNotIn("ipCountry",session)
                    self.assertEqual(post("/panel/status",signed(101))["membership"],state)
                    for route in ("/region/PE","/national/PE"):
                        with self.assertRaises(HTTPError) as error:
                            post(route,signed(101))
                        self.assertEqual(error.exception.code,403)
                with self.assertRaises(HTTPError) as error:
                    post("/panel/status",signed(101,3700))
                self.assertEqual(error.exception.code,403)
            finally:
                server.shutdown()
                worker.join()
