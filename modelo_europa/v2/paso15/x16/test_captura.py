"""Pruebas sin red y sin lectura de secretos. Ejecutar con unittest."""
import json
import sqlite3
import unittest
from unittest.mock import patch

from capturar import (Game, allowed, balance, batch, Client, connect, consensus, epoch,
                      extract, init, matches, month, paired, plan, save, stamp, Stop,
                      summary, Temporary, track)
from plan import H, club, slots

T = epoch("2027-01-24T16:00:00Z")
G = Game(T,"ENG","arsenal","chelsea")


def fixture(when):
    def book(k):
        return {"key":k,"markets":[
            {"key":"h2h","last_update":stamp(when),"outcomes":[
                {"name":n,"price":v} for n,v in zip(("Arsenal","Draw","Chelsea"),(2,3,4))]},
            {"key":"totals","last_update":stamp(when),"outcomes":[
                {"name":n,"point":2.5,"price":1.9} for n in ("Over","Under")]}]}
    return {"id":"evt","sport_key":"soccer_epl","home_team":"Arsenal","away_team":"Chelsea",
            "commence_time":stamp(T),"bookmakers":[book(k) for k in ("a","b","c","matchbook")]}


def headers(cost=0,left=500):
    return {"x-requests-last":str(cost),"x-requests-remaining":str(left),
            "x-requests-used":str(500-left)}


class Checks(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        init(self.db)
        self.addCleanup(self.db.close)
        self.now = T-24*H
        mock=patch("time.time",side_effect=lambda:self.now)
        mock.start()
        self.addCleanup(mock.stop)

    def test_identity(self):
        a = fixture(self.now)
        self.assertIn(G,matches("ENG",[a]))
        self.assertNotIn(G,matches("ENG",[a,a]))
        self.assertNotIn(G,matches("ENG",[dict(a,commence_time=stamp(T+60))]))
        self.assertNotIn(G,matches("ENG",[dict(a,home_team="Chelsea",away_team="Arsenal")]))
        self.assertEqual(club("ENG","Spurs"),club("ENG","Tottenham Hotspur"))

    def test_share(self):
        g2 = Game(T+24*H,"ENG","b","c")
        self.assertEqual(slots([G,g2])[g2]["P"],T-300)
        jobs = plan([G,g2],T-25*H,{},set())
        self.assertEqual(len(jobs),3)
        self.assertEqual(len(jobs["ENG",T-300]),4)

    def test_windows(self):
        for phase,low,high in [("C",120,600),("P",43200,129600)]:
            for age in (low,high):
                self.assertTrue(allowed(G,phase,T-age))
            for age in (-1,0,low-1,high+1):
                self.assertFalse(allowed(G,phase,T-age))
        self.assertFalse(plan([G],T-119,{},set()))

    def test_budget(self):
        games = [Game(T+i*H,"ENG",str(i),"b") for i in range(50)]
        for n in (0,1,2,10,29,40):
            jobs = plan(games,self.now,{month(T):n},set())
            self.assertLessEqual(sum(len({m for _,_,m in a}) for a in jobs.values()),n)
            for job in jobs.values():
                if any(m=="totals" for g,s,m in job):
                    self.assertTrue(any(m=="h2h" for g,s,m in job))

    def test_protect(self):
        done = {(G.key,"P",m) for m in ("h2h","totals")}
        jobs = plan([G,Game(T+3*H,"ITA","a","b")],T-H,{month(T):2},done)
        self.assertEqual(len(jobs["ENG",T-300]),2)
        self.assertEqual(len(jobs),1)

    def test_split_month(self):
        start = epoch("2027-02-01T14:00:00Z")
        g = Game(start,"ENG","a","b")
        jobs = plan([g],start-25*H,{"2027-01":2,"2027-02":1},set())
        self.assertEqual(len(jobs),2)
        self.assertTrue(all(m=="h2h" for j in jobs.values() for _,_,m in j))

    def test_stale(self):
        for age in (181,-2):
            self.assertFalse(extract(fixture(self.now-age),"h2h","C",self.now)[0])
        self.assertFalse(extract(fixture(self.now-601),"h2h","P",self.now)[0])
        self.assertEqual(len(extract(fixture(self.now-180),"h2h","C",self.now)[0]),4)

    def test_line(self):
        f = fixture(self.now)
        for b in f["bookmakers"]:
            b["markets"][1]["outcomes"][1]["point"]=3.5
            b["markets"][0]["outcomes"][0]["price"]=1
        for m in ("totals","h2h"):
            self.assertFalse(extract(f,m,"P",self.now)[0])

    def test_paired(self):
        report = {(G,"P","h2h")}
        track(self.db,[G],self.now)
        save(self.db,report,{G:fixture(self.now)},1,self.now,{})
        save(self.db,report,{},2,self.now+1,{})
        save(self.db,{(G,"C","h2h")},{G:fixture(T-300)},3,T-300,{})
        pre,close = self.db.execute("SELECT * FROM sample ORDER BY received").fetchall()
        self.assertEqual(pre["call"],1)
        a,b=paired(pre,close)
        self.assertAlmostEqual(sum(a),1)
        self.assertEqual(a,b)
        self.assertIsNone(paired(pre,dict(close,event="other")))
        self.assertEqual(summary(self.db,T)["2027-01 ENG h2h"]["pares_comparables"],1)
        for statement in ("DELETE FROM sample","UPDATE sample SET event='x'"):
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(statement)

    def test_market(self):
        prices = extract(fixture(self.now),"h2h","P",self.now)[0]
        self.assertAlmostEqual(sum(consensus(prices)),1)
        self.assertIsNone(consensus(prices,{"a","b","matchbook"}))

    def test_quota(self):
        c = Client(self.db,"dummy",lambda url:(headers(0,21),b"[]"))
        with self.assertRaises(Stop):
            c.query("ENG",["evt"])
        c.query("ENG")
        self.assertEqual(balance(self.db,month(T)),(0,0,0,1))
        with self.assertRaises(Stop):
            c.query("ENG",["evt"])
        with self.assertRaises(Stop):
            c.query("ENG",["evt"],True,True)
        self.assertEqual(balance(self.db,"2027-02"),(0,0,0,0))

    def test_atomic(self):
        c = Client(self.db,"dummy",lambda url:(headers(0,471),b"[]"))
        c.query("ENG")
        self.assertEqual(balance(self.db,month(T)),(0,0,421,30))
        c.fetch=lambda url: (_ for _ in ()).throw(TimeoutError())
        with self.assertRaises(Temporary):
            c.query("ENG",["evt"],True)
        self.assertEqual(balance(self.db,month(T))[0],2)

    def test_replay(self):
        calls=[]
        def fake(url):
            cost = 2 if "/odds?" in url else 0
            calls.append(cost)
            return headers(cost,500-sum(calls)),json.dumps([fixture(self.now)])
        client = Client(self.db,"test",fake)
        batch(client,"ENG",{(G,"P","h2h"),(G,"P","totals")},{})
        self.assertEqual(calls,[0,2])
        done = {tuple(r) for r in self.db.execute("SELECT game,phase,market FROM sample")}
        self.assertEqual(len(done),2)
        self.assertEqual(list(plan([G],self.now,{},done)),[("ENG",T-300)])

    def test_retry_limit(self):
        def fake(url):
            if "/odds?" in url:
                raise TimeoutError()
            return headers(),json.dumps([fixture(self.now)])
        c=Client(self.db,"dummy",fake)
        for _ in range(2):
            with self.assertRaises(Temporary):
                batch(c,"ENG",{(G,"P","h2h")},{})
        batch(c,"ENG",{(G,"P","h2h")},{})
        self.assertEqual(balance(self.db,month(T))[:2],(1,1))

    def test_rescheduled(self):
        track(self.db,[G],self.now)
        track(self.db,[Game(T+H,"ENG","arsenal","chelsea")],self.now+1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM schedule").fetchone()[0],2)
        self.assertEqual(dict(self.db.execute("SELECT game,active FROM change_log ORDER BY seen"))[G.key],0)

    def test_admission_on_receipt(self):
        entries={(G,"C","h2h")}
        for at in (T-119,T,T+300):
            self.assertEqual(save(self.db,entries,{G:fixture(at)},3,at,{})["fuera_ventana"],1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM sample").fetchone()[0],0)

    def test_both_phases_same_slot(self):
        g2=Game(T+24*H,"ENG","arsenal","chelsea")
        def fake(url):
            a = fixture(self.now)
            b = dict(a,id="evt2",commence_time=stamp(g2.start))
            return headers(1,499) if "/odds?" in url else headers(),json.dumps([a,b])
        c=Client(self.db,"dummy",fake)
        self.now=T-300
        batch(c,"ENG",{(G,"C","h2h"),(g2,"P","h2h")},{})
        self.assertEqual(balance(self.db,month(T))[:2],(1,0))
        self.assertEqual(self.db.execute("SELECT count(distinct call) FROM sample").fetchone()[0],1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM sample").fetchone()[0],2)

    def test_no_paid_request_without_identity(self):
        def fake(url):
            self.assertNotIn("/odds?",url)
            return headers(),json.dumps([dict(fixture(self.now),commence_time=stamp(T+3600))])
        batch(Client(self.db,"dummy",fake),"ENG",{(G,"P","h2h")},{})
        self.assertEqual(self.db.execute("SELECT status FROM sample").fetchone()[0],"sin_cruce_exacto")
        self.assertEqual(balance(self.db,month(T))[0],0)

    def test_full_quota(self):
        c=Client(self.db,"dummy",lambda url:(headers(),b"[]"))
        c.query("ENG")
        for i in range(225):
            c.fetch=lambda url:(headers(2,498-i*2),b"[]")
            c.query("ENG",["evt"],True)
        self.assertEqual(balance(self.db,month(T)),(450,0,0,30))
        with self.assertRaises(Stop):
            c.query("ENG",["evt"])
        for i in range(15):
            c.fetch=lambda url:(headers(2,48-i*2),b"[]")
            c.query("ENG",["evt"],True,True)
        self.assertEqual(balance(self.db,month(T)),(450,30,0,0))
        with self.assertRaises(Stop):
            c.query("ENG",["evt"],False,True)

    def test_no_guess_on_headers(self):
        for h in ({},headers(0,480)|{"x-requests-used":"0"}):
            c=Client(self.db,"dummy",lambda url:(h,b"[]"))
            with self.assertRaises(Stop):
                c.query("ENG")
            with self.assertRaises(Stop):
                c.query("ENG",["evt"])
