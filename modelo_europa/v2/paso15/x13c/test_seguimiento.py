import unittest,tempfile
from datetime import datetime,timezone,timedelta
from copy import deepcopy
from .seguimiento import *
from .medicion import compare,pair

NOW=datetime(2026,12,28,12,tzinfo=timezone.utc)
def fixture(i=1):
    return dict(id=str(i),partido=['Premier League','2026-12-29',17,'H'+str(i),'A'],
        emitido=r.iso(NOW),inicio=r.iso(NOW+timedelta(hours=18)),
        V2_cal=dict(emitido=r.iso(NOW),version='V2-T080',probabilidad=[.5,.3,.2]),
        V2=dict(hasta='2026-12-26',version='V2-combinada-paso14',marcadores=[1,2,3],
                estimacion=[[1.]*10,[1.]*10]))

def row(b):
    return dict(id=b['id'],partido=b['partido'],inicio=b['inicio'],version=VERSION,modelo=MODEL_SHA,
        ultimo='2026-12-26',V2=b['V2']['estimacion'],X13=deepcopy(b['V2']['estimacion']),
        v2_hash=proof(b),probabilidad=b['V2_cal']['probabilidad'],marcadores=b['V2']['marcadores'])

class Controls(unittest.TestCase):
    def test_window(self):
        b=fixture()
        cal={tuple(b['partido']):b['inicio']}
        def take(t):return choose({'1':b},{},cal,set(cal),t)[0]
        self.assertEqual(take(NOW),[b])
        self.assertFalse(take(NOW+timedelta(hours=18)))
        self.assertFalse(take(NOW-timedelta(hours=8)))
        cal[tuple(b['partido'])]=r.iso(NOW+timedelta(hours=20))
        self.assertFalse(take(NOW))

    def test_cap(self):
        pool=[fixture(i) for i in range(303)]
        cal={tuple(b['partido']):b['inicio'] for b in pool}
        todo,_=choose({b['id']:b for b in pool},{},cal,set(cal),NOW)
        self.assertEqual(len(todo),300)
        remaining,_=choose({b['id']:b for b in pool},{b['id']:b for b in todo},cal,set(cal),NOW)
        self.assertFalse(remaining)

    def test_integrity(self):
        b=fixture()
        sealed=row(b)
        for j in INDEX:sealed['X13'][0][j]=2.
        unchanged(sealed,b)
        sealed['X13'][0][0]=2.
        with self.assertRaises(ValueError):unchanged(sealed,b)
        b['V2']['hasta']='2026-12-24'
        with self.assertRaises(ValueError):unchanged(sealed,b)

    def test_immutable(self):
        b=fixture()
        cfg=dict(utc=r.iso(NOW))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            commit(p,[row(b)],{},lambda:NOW)
            used=audit(p,{'1':b},cfg)
            with self.assertRaises(ValueError):commit(p,[row(b)],used,lambda:NOW)
            self.assertEqual(audit(p,{'1':b},cfg),used)
            with self.assertRaises(ValueError):commit(p,[row(fixture(2))],used,lambda:NOW+timedelta(hours=18))

    def test_history(self):
        key=('2026-12-29','ENG',17,'h','a')
        data={('2026-12-24',lg,14,'h','a'):np.ones((2,12)) for lg in r.FOLDERS}
        result=inputs(data,key,'2026-12-26')[0]
        for day,week in [('2026-12-29',16),('2026-12-28',16),('2026-12-23',17),('2027-01-01',16)]:
            data[day,'ENG',week,'h','a']=np.ones((2,12))*100
        np.testing.assert_equal(inputs(data,key,'2026-12-26')[0],result)

    def test_final(self):
        b=row(fixture())
        end=NOW+timedelta(days=1)
        final=dict(start=b['inicio'],event='a',checked=r.iso(end),stats=[[1]*12,[1]*12])
        cache={'1':final}
        self.assertFalse(pair([b],cache,NOW)[0])
        self.assertEqual(len(pair([b],cache,end)[0]),1)
        final['stats'][1][7]=None
        self.assertFalse(pair([b],cache,end)[0])
        final['stats'][1][7]=1
        final['start']=r.iso(NOW)
        self.assertFalse(pair([b],cache,end)[0])

    def test_decision(self):
        a=np.ones((2,3))
        data=[(str(i%20),np.stack([a*2,a]),a) for i in range(300)]
        self.assertIn('insuficiente',compare(data[:299])[3])
        self.assertIn('revisión manual',compare(data)[3])
        for _,mu,_ in data:mu[1,:,0]=3
        self.assertIn('No cumple',compare(data)[3])

if __name__=='__main__':unittest.main()
