import unittest
from unittest.mock import patch
import sys
from pathlib import Path
import numpy as np
from tools import admin_lab as lab,live_preview
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modelo_europa'))
import copas

class TestCopas(unittest.TestCase):
    def test_historia_estricta_faltantes(self):
        history=[('2026-10-10','UEFA_1_champions-league','B',np.array([[1,11,2,3,np.nan],[0,9,4,7,np.nan]]))]
        x,meta=copas.features('2026-10-10',history)
        self.assertFalse(x.any())
        self.assertEqual(meta['n'],0)
        x,meta=copas.features('2026-10-11',history)
        self.assertEqual(meta['n'],1)
        self.assertTrue(x[0,0])
        self.assertEqual(x[4,4],0)
        self.assertEqual(x[4,5],0)

    def test_resultado_objetivo_aislado(self):
        import datetime
        start=datetime.date(2026,8,1)
        games=[dict(liga='A',jornada=i,fecha=str(start+datetime.timedelta(days=i)),local='X',visita='Y',
                    real=[[i%3,12,4,3,9,0,0,0,2,2],[0,10,2,2,8,1,0,2,2,3]],
                    estimacion=[[1.,11.,3.,5.,10.,1,0,0,0,2],[1.,12.,3.,4.,12.,1,0,1,2,2]])
               for i in range(85)]
        cups={'X':[('2026-10-19','UEFA_1_europa-league','Z',np.ones((2,5)))]}
        old=list(copas.train(games,cups))[-1]
        games[-1]['real'][0][0]=8
        games[-2]['jornada']=games[-1]['jornada']
        new=list(copas.train(games,cups))[-1]
        self.assertEqual(new[-1],83)
        games[-2]['real'][0][1]=50
        games[-1]['real'][0][0]=0
        np.testing.assert_allclose(new[1],list(copas.train(games,cups))[-1][1])
        self.assertEqual(old[2][0]['n'],1)
        self.assertFalse(np.allclose(old[1],games[-1]['estimacion']))

    def test_regiones_y_autorizacion(self):
        books=live_preview.NATIONAL
        for code,n in [('AR',24),('US',51),('CA',13),('GB',4),('CH',2)]:
            self.assertEqual(len(lab.catalog_zones(code,books[code])),n)
        with self.assertRaises(ValueError):lab.payload('/modelo/casas/PE/0',{'id':7},8,catalog=books)
        with self.assertRaises(ValueError):lab.payload('/modelo/cuotas/d1/PE/0',{'id':8},8,catalog=books)
        with self.assertRaises(ValueError):lab.directory('PE',books['PE'],1)
        for code,entries in books.items():
            self.assertEqual(len(lab.directory(code,entries,0)['books']),len(entries))
            for i,z in enumerate(lab.catalog_zones(code,entries),1):
                result=lab.directory(code,entries,i)
                for b in result['books']:
                    for s in b['sites']:
                        self.assertTrue(s['url'].startswith('https://'))
                        self.assertTrue(not s['zones'] or z in s['zones'])
        self.assertFalse(lab.directory('US',books['US'],lab.catalog_zones('US',books['US']).index('California')+1)['books'])
