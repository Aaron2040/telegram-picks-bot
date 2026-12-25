from . import cierre as c, registro as r,politica as pol
import unittest,tempfile
from pathlib import Path
class TestCierre(unittest.TestCase):
    def setUp(self):
        self.t=r.parse('2026-12-26T12:30Z');self.earlier=self.t-r.timedelta(seconds=25)
        self.b=dict(id='abc',inicio=r.iso(self.t))
        self.fx=dict(kick=r.iso(self.t),teams=['2','5'],id='3',code='bel.1')
        self.event=dict(id='3',date=self.fx['kick'],status=dict(type=dict(state='pre',name='STATUS_SCHEDULED')),
            competitors=[dict(homeAway=side,team={'id':i}) for side,i in [('home','2'),('away','5')]])
        self.price=dict(provider=dict(name='DraftKings',id='100'),homeTeamOdds=dict(moneyLine=-250,team={'id':'2'}),
            drawOdds=dict(moneyLine=400),awayTeamOdds=dict(moneyLine=550,team={'id':'5'}))
        self.doc=dict(header=dict(competitions=[self.event]),pickcenter=[self.price])
    def test_market(self):
        x=c.espn(self.doc,self.b,self.fx,self.earlier)[0]
        self.assertEqual(x['cuotas'],[1.4,5.,6.5])
        self.assertEqual(x['casa'],'DraftKings')
        self.price.pop('drawOdds')
        self.assertFalse(c.espn(self.doc,self.b,self.fx,self.earlier))
    def test_wrong(self):
        for change in [dict(id='2'),dict(date=r.iso(self.earlier)),dict(status=dict(type=dict(state='in')))]:
            with self.assertRaises(ValueError):
                c.espn(self.doc|dict(header=dict(competitions=[self.event|change])),self.b,self.fx,self.earlier)
        with self.assertRaises(ValueError):c.espn(self.doc,self.b,self.fx,self.t)
        with self.assertRaises(ValueError):c.espn(self.doc,self.b,self.fx|dict(teams=['5','2']),self.earlier)
    def test_windows(self):
        secs=[300,90,25]
        self.assertEqual(c.windows(self.b,self.earlier,secs),'25')
        self.assertEqual(c.windows(self.b,self.t,secs),'cerrado')
        self.assertFalse(c.scheduled({'abc':self.b},{('abc','25')},self.earlier,secs))
        self.assertEqual(c.scheduled({'abc':self.b},set(),self.t,secs),{'abc':'cerrado'})
    def test_commit(self):
        caps=c.espn(self.doc,self.b,self.fx,self.earlier)
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)
            with self.assertRaises(ValueError):c.store_batch(dest,caps,[],[],{'abc':self.b},lambda:self.t)
            self.assertFalse(list(dest.iterdir()))
            f=c.store_batch(dest,caps,[],[],{'abc':self.b},lambda:self.earlier)
            self.assertEqual(caps,r.records(f/'cuotas.jsonl'))
        with self.assertRaises(ValueError):c.snapshot(self.b,caps,self.earlier)
        end=c.snapshot(self.b,caps+[dict(caps[0],emitido=r.iso(self.t),cuotas=[9,9,9])],self.t)
        self.assertEqual(end['casas']['draftkings']['cuotas'],[1.4,5.,6.5])
        self.assertEqual(end['antiguedadSeg']['draftkings'],25)
