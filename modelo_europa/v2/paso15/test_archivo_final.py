"""La retirada de un encuentro del calendario no invalida sus sellos."""
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from . import diario as d, resumen_sellados as su


class TestArchivo(TestCase):
    def collect(self, start=None, agenda=None):
        game = ('Premier League','2026-12-26',17,'A','B')
        b = dict(id='k', partido=list(game), inicio='2026-12-26T12:30Z',
                 emitido='2026-12-24T07:05Z', V2=dict(hasta='2026-12-22',estimacion=[[1],[1]],
                 marcadores=[dict(local=i,visita=1) for i in range(3)]),
                 V2_cal=dict(emitido='2026-12-24T07:08Z',version='T',probabilidad=[.5,.3,.2]))
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            cache=folder/'finales.json'
            if start:
                d.x5.write_once(cache,dict(k=dict(start=start,checked='2026-12-26T16:00Z',event='12')))
            with patch.object(d,'STORE',folder),patch.object(d.c,'CACHE',cache), \
                 patch.object(d.r,'now',return_value=d.r.parse('2026-12-27T16:00Z')), \
                 patch.object(d.r,'calendar',return_value={game:agenda} if agenda else {}), \
                 patch.object(d.x5,'paired',return_value=({'k':b},{})),patch.object(d.x5,'quotes',return_value={}), \
                 patch.object(d.x5,'audit'),patch.object(d.x5,'BOOK',folder/'lotes'), \
                 patch.object(d,'read',return_value={}):
                return d.collect(save=False)

    def test_muestra_comun_sin_imputar_ausencias(self):
        actual={'a':dict(stats=[[1,4,None],[0,5,2]])}
        base=dict(probabilidad=[.6,.2,.2],
                  marcadores=[dict(local=i,visita=0) for i in (1,0,2)])
        v={'a':dict(base,estimacion=[[.5,4,2],[.1,5,1]])}
        p={'a':dict(base,estimacion=[[.9,None,0],[.9,5]])}
        left=su.summary(v,actual,['a'],p)
        right=su.summary(p,actual,['a'],v)
        self.assertEqual(left[0],[1,1,1])
        self.assertEqual(left[2],(3,3))
        self.assertEqual(right[2],(2,3))
        self.assertAlmostEqual(left[3],.2)
        self.assertNotIn(2,left[-1])

    def test_matriz_sin_cantidades(self):
        actual={'a':dict(stats=[[1,4],[0,5]])}
        pred={'a':dict(probabilidad=[.6,.2,.2],estimacion=[[],[]],
                       marcadores=[dict(local=i,visita=0) for i in (0,1,2)])}
        result=su.summary(pred,actual,['a'],pred)
        self.assertEqual(result[0],[1,0,1])
        self.assertEqual(result[2],(0,0))
        self.assertIsNone(result[3])

    def test_final_archivado(self):
        item=self.collect('2026-12-26T12:30Z')
        self.assertIn('k',item)
        self.assertIsNone(item['k']['utc'])
        self.assertIn('V2',item['k']['modelos'])

    def test_sin_acta_o_cambio_de_hora(self):
        self.assertFalse(self.collect())
        self.assertFalse(self.collect('2026-12-26T15:00Z'))
        self.assertFalse(self.collect('2026-12-26T12:30Z','2026-12-28T12:30Z'))
