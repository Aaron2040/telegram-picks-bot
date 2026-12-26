import csv
import json
import os
import unittest
import numpy as np
from . import modelo, motor, mercado


class TestX5(unittest.TestCase):
    def setUp(self):
        self.v2 = dict(probabilidad=[.5,.25,.25],estimacion=[[1,12,5,4,9,2,0,3,2,2,50,None]]*2)

    def test_compacto(self):
        cfg = modelo.catalogo()
        self.assertEqual(set(cfg['cantidades']),set(motor.FIELDS))
        used = []
        def get(name):
            used.append(name)
            return self.v2['estimacion']
        out = modelo.predecir(self.v2,get,r4=[.25,.25,.5],cuotas=[2,3,4,1.95,1.95])
        self.assertEqual(set(used),set(cfg['fuentes_cantidades'])-{'V2'})
        self.assertFalse(set(used)&set(cfg['archivadas_para_cantidades']))
        self.assertEqual(out['origen']['marcadores'],'M1')
        self.assertEqual(out['probabilidad'],[.25,.25,.5])
        self.assertEqual(len({(s['local'],s['visita']) for s in out['marcadores']}),5)
        json.dumps(out,allow_nan=False)

    def test_respaldo(self):
        for q in [None,[2,3,4,1.3,-.25],[2,3,4],[2,3,4,None,2]]:
            out = modelo.predecir(self.v2,lambda _:None,cuotas=q,desgaste=[1.4,1.1])
            self.assertEqual(out['origen']['marcadores'],'X41-E')
            self.assertEqual(out['probabilidad'],self.v2['probabilidad'])
            self.assertEqual(out['estimacion'],self.v2['estimacion'])
        out = modelo.predecir(self.v2,lambda _:None)
        self.assertEqual(out['origen']['marcadores'],'V2')
        with self.assertRaises(ValueError):
            modelo.predecir(self.v2,lambda _:None,r4=[.6,.4,.4])

    def test_cortes(self):
        n = 108
        days = np.r_[np.arange(105),105,105,106]+1
        week = np.r_[np.full(100,2),np.full(5,8),7,7,8]
        a = dict(d=days,w=week,lg=np.array(['ESP']*n),y=np.zeros((n,2,12)))
        pool = {'V2':np.zeros_like(a['y']),'otro':np.ones_like(a['y'])}
        a['y'][0:51] = 1
        _,orig,last = motor.routes(a,pool)
        self.assertEqual(last[105],100)
        self.assertTrue((orig[105]==1).all())
        a['y'][100:] = 1
        _,after,_ = motor.routes(a,pool)
        np.testing.assert_equal(orig[105:107],after[105:107])
        self.assertTrue((after[:100]==0).all())

    def test_matriz(self):
        quotes = [[2.2,3.1,3.75,1.7,2.3],[3.,3.,2.,2.,2.]]
        _,m,_ = mercado.fit(quotes,-.07)
        self.assertTrue((m>=0).all())
        np.testing.assert_allclose(m.sum((1,2)),1)
        np.testing.assert_allclose(m[0],mercado.fit(quotes[:1],-.07)[1][0])
        with self.assertRaises(ValueError):
            motor.leading(m*2)

    def test_pares(self):
        x = np.array([1.,np.nan,0.,0.])
        y = np.array([1.,1.,1.,0.])
        summary = motor.summary(x,y,np.array([1,1,2,2]))
        self.assertEqual(summary[:2],[3,2])
        self.assertAlmostEqual(summary[4],1/3)

    def test_orden(self):
        from .entradas import ordered
        with self.assertRaises(ValueError):
            ordered(['a','b'],[dict(id='a'),dict(id='a')])

    def test_entrega(self):
        path = modelo.CATALOG.with_name('comparacion.csv')
        with path.open(encoding='utf-8-sig') as f:
            records = {(r['versión'],r['muestra'],r['métrica']):r for r in csv.DictReader(f)}
        for key in ['Top 3','Top 1','1X2','Nueve estadísticas']:
            for field in ['partidos','aciertos X5','aciertos V2']:
                tally = lambda k:int(records['X5',k,key][field])
                self.assertEqual(tally('Total'),tally('Respaldo')+tally('M1'))

    @unittest.skipUnless(os.environ.get('X5_LOCAL')=='1','Requiere los archivos privados')
    def test_equivalencia(self):
        from . import entradas as src
        a,g = src.current()
        pool = src.candidates(a,g)
        ix,grid,_ = src.market(g)
        odds = src.offers_for(g)
        cfg = modelo.catalogo()
        with np.load(src.HERE/'privado/compacto.npz') as pack:
            np.testing.assert_equal(pack['ids'],a['id'])
            for i in range(len(g)):
                out = modelo.predecir(dict(estimacion=a['s'][i],probabilidad=a['p'][i]),
                                      lambda name:pool[name][i],r4=a['r4'][i],desgaste=a['backup'][i],
                                      cuotas=odds.get(i),config=cfg)
                np.testing.assert_equal(pack['marcadores'][i],[[q['local'],q['visita']] for q in out['marcadores']])
                np.testing.assert_equal(pack['estimacion'][i],np.array(out['estimacion'],float))
                np.testing.assert_equal(pack['probabilidad'][i],out['probabilidad'])
                self.assertEqual(pack['mercado'][i],out['origen']['marcadores']=='M1')


if __name__=='__main__':
    unittest.main()
