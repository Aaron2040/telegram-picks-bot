import unittest
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from . import diario as d

class TestDiario(unittest.TestCase):
    def test_remates(self):
        a={'estimacion':[[1,4,3],[2,8,1]], 'origen':{'cantidades':{'Remates':'H'}}}
        b=d.x52(a,{'estimacion':[[4,11,2],[3,9,4]]})
        self.assertEqual(b['estimacion'],[[1,11,3],[2,9,1]])
        self.assertEqual(a['estimacion'][0][1],4)
        self.assertEqual(a['origen']['cantidades']['Remates'],'H')

    def test_ventana(self):
        t=d.r.now()
        self.assertEqual([d.due(t,t+timedelta(hours=h)) for h in (-1,0,2,24,25,26)],
                         [False,False,True,True,True,False])

    def test_sello(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'lote'
            t=d.r.now()
            with self.assertRaises(ValueError):d.x5.write_once(p,{},t)
            d.x5.write_once(p,{'a':2},t+timedelta(hours=1))
            with self.assertRaises(FileExistsError):d.x5.write_once(p,{'a':3})
            self.assertEqual(d.read(p),{'a':2})

    def test_csv_inmutable(self):
        from .publicar_sellados import validate_csv
        g=dict(partido=['España','2026-12-28',17,'A','B'],inicio='2026-12-28T12:00:00Z',
               utc='2026-12-27T12:00:00Z',modelos={},faltan={m:'Sin datos' for m in d.MODELS})
        text=d.table({'g':g},{})
        validate_csv(text,text)
        with self.assertRaises(ValueError):validate_csv(text,text.replace('Sin datos','otro'))

    def test_aviso(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'estado.json'
            t=d.r.now()
            d.success(path,t)
            alerts=[]
            for h in (23,24,25):d.watch(path,t+timedelta(hours=h),alerts.append)
            self.assertEqual(len(alerts),1)
