import unittest
import numpy as np
from modelo_europa.indicadores import rank_events, all_events, breakdown, observed

class IndicadoresTest(unittest.TestCase):
    def test_solo_tres_distintos_y_en_orden(self):
        sim=np.zeros((5,2,10),dtype=np.uint16)
        sim[:,:,0]=[[2,1],[2,1],[1,0],[2,2],[1,2]]
        sim[:,:,1]=[[11,20],[11,22],[11,21],[11,20],[11,20]]
        sim[:,:,3]=[[5,3],[6,2],[7,1],[4,4],[3,6]]
        sim[:,:,4]=[[9,8],[8,7],[10,8],[8,9],[10,10]]
        ranks=rank_events(sim)
        self.assertEqual([r['hits'] for r in ranks],[5,4,3])
        self.assertEqual([r['stat'] for r in ranks],[1,3,0])
        self.assertEqual([r['option'] for r in ranks],[11,8,3])
        self.assertEqual([r['side'] for r in ranks],[0,2,2])
        self.assertTrue(all('limits' not in r for r in ranks))

    def test_totales_exactos_y_lados(self):
        sim=np.zeros((4,2,10),dtype=int)
        sim[:,:,0]=[[1,1],[1,1],[0,0],[0,3]]
        sim[:,:,1]=[[11,11],[18,4],[10,10],[12,10]]
        entries=breakdown(sim)
        found={(r['side'],r['stat']):(r['option'],r['hits']) for r in entries}
        self.assertEqual(found[2,1],(22,3))
        self.assertEqual(found[1,1],(10,2))
        self.assertNotIn((2,6),found)
        for e in entries:
            self.assertEqual(e['hits'],sum(observed(real,e)==e['option'] for real in sim))

    def test_conteo_cero_y_cambio_de_partido(self):
        sim=np.zeros((3,2,5),dtype=int)
        sim[:,1,4]=[8,8,9]
        sim[:,0,4]=[1,2,3]
        self.assertEqual(rank_events(sim)[0]['option'],0)
        self.assertEqual(rank_events(sim)[1]['side'],1)
        sim[:,1,0]=2
        self.assertEqual(rank_events(sim)[0]['option'],2)
