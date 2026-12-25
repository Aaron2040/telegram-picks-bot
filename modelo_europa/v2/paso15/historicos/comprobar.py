import unittest
from datetime import date,timedelta
from estudio import *
from cobertura import consensus,prices

def sample():
    rows=[]
    for i in range(47):
        rows.append(dict(league='Prueba',year=2023,clubs=('Local','Visita'),day=(date(2023,8,1)+timedelta(days=i)).isoformat(),
            shots=((9,4),(6,3)),score=(i%3,1),sign=[2,1,0][i%3],pre=np.array([.4,.3,.3]),close=np.array([.35,.4,.25])))
    return rows

class Control(unittest.TestCase):
    def test_same_day(self):
        rows=sample()
        a=list(by_year(rows,2023))
        self.assertEqual(len(a),17)
        rows[30].update(score=(6,0),shots=((32,14),(3,1)))
        b=list(by_year(rows,2023))
        np.testing.assert_array_equal(a[0]['p'],b[0]['p'])
        self.assertTrue(all(x['hasta']<x['x']['day'] for x in a))
        self.assertFalse(np.allclose(a[1]['p'],b[1]['p']))

    def test_odds(self):
        vals=dict(B365H='2',B365D='3',B365A='5',BWH='2',BWD='3',BWA='5',B365CH='1.1',B365CD='8',B365CA='14')
        self.assertIsNone(consensus(prices(vals,True)))
        np.testing.assert_allclose(consensus(prices(vals)),np.array([.5,1/3,.2])/(.7+1/3))

    def test_holdout(self):
        g=list(by_year(sample(),2023))
        first=fit(g)
        g[0]['x']['close']=np.array([.1,.85,.05])
        self.assertEqual(first,fit(g))
        g[0]['x']['year']=2025
        with self.assertRaises(AssertionError):fit(g)

    def test_pair(self):
        group=list(by_year(sample(),2023))
        r=measure(group,fit(group),reps=50)
        self.assertEqual(r['metricas']['H2-H1']['ll'],[0,0,0])
        self.assertEqual(r['marcadores']['V2r'],r['marcadores']['V2r_remates'])

    def test_shots(self):
        rows=sample()
        rows.append(dict(rows[0],year=2024,day='2024-07-15'))
        rows.append(dict(rows[1],year=2024,day='2024-07-16'))
        a=list(by_year(rows,2024))[0]
        rows[1]['shots']=((30,24),(1,1))
        b=list(by_year(rows,2024))[0]
        np.testing.assert_array_equal(a['p'],b['p'])
        self.assertFalse(np.allclose(a['q'],b['q']))

    def test_ll_rps(self):
        np.testing.assert_allclose(loss(np.array([[.6,.3,.1]]),np.array([0])),[[-math.log(.6),.085]])

    def test_no_overwrite(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'prueba.json'
            seal(path,[1])
            with self.assertRaises(FileExistsError):seal(path,[2])
            self.assertEqual(json.loads(path.read_bytes()),[1])

if __name__=='__main__':unittest.main()
