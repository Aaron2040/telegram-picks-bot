import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from . import seguimiento as f
from .informe import report, paired
from .. import protocolo
from ..registro import parse

START = '2026-12-27T15:00:00Z'
BEFORE = '2026-12-27T13:00:00Z'
NOW = parse('2026-12-28T14:00:00Z')


def row(i):
    a = [[1]*10+[50,None] for _ in range(2)]
    b = [side.copy() for side in a]
    b[0][4] = 2
    return dict(id=str(i),partido=['Liga','2026-12-27',17,str(i),'B'], version=f.VERSION,
                emitido=BEFORE,v2_utc=BEFORE,inicio=START,base=a,c1=b,usados=['faltas'])


def final(i):
    return dict(start=START,event=str(i),checked='2026-12-27T18:00Z',stats=row(i)['c1'])


class Seguimiento(unittest.TestCase):
    def test_capacity_and_idempotence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            def add(batch):
                f.commit(path,batch,lambda:parse(BEFORE))
            add([row(i) for i in range(299)])
            with self.assertRaises(ValueError):
                add([row(0)])
            with self.assertRaises(ValueError):
                add([row(299),row(300)])
            add([row(299)])
            with self.assertRaises(ValueError):
                add([row(300)])
            self.assertEqual(len(f.audit(path)),300)
            next((path/'lotes').glob('*.json')).write_text('[]')
            with self.assertRaises(ValueError):
                f.audit(path)

    def test_late(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(Exception):
                f.commit(Path(tmp),[row(0)],lambda:parse(START))
            self.assertFalse(f.audit(Path(tmp)))

    def test_window(self):
        b = dict(row(0), V2_cal=dict(version='V2-T080',emitido=BEFORE),
                 V2=dict(version='V2-combinada-paso14',hasta='2026-12-26'))
        schedule = {tuple(b['partido']): START}
        def selected(now=BEFORE,used=None):
            return f.select({'0':b},used or {},schedule,parse(now))[0]
        self.assertEqual(selected(),[b])
        self.assertFalse(selected(START))
        self.assertFalse(selected('2026-12-26T10:00Z'))
        self.assertFalse(selected(used={'0':b}))
        b['V2']['hasta']='2026-12-27'
        self.assertFalse(selected())
        b['V2']['hasta']='2026-12-26'
        schedule.clear()
        self.assertFalse(selected())

    def test_fourth_slot_only(self):
        f.guard({})
        with self.assertRaises(ValueError):
            f.guard({'A':'retador'})
        with patch.object(protocolo,'reserved',return_value=True):
            with self.assertRaises(ValueError):
                protocolo.authorize('A',[])

    def test_paired(self):
        cache = {'0':final(0),'1':final(1),'2':final(2),'4':final(4)}
        cache['1']['start'] = BEFORE
        cache['2']['stats'][0][10] = None
        cache['4']['event'] = '0'
        rows = [row(i) for i in range(5)]
        pairs,status = paired(rows,cache,NOW)
        self.assertEqual(len(pairs),1)
        self.assertEqual(sum(status.values()),4)
        text,n = report(rows,cache,NOW,{},300)
        self.assertEqual(n,1)
        self.assertIn('17 (94.44 %)|18 (100.00 %)',text)
        self.assertIn('7 (87.50 %)|8 (100.00 %)',text)
        self.assertIn('muestra insuficiente',text)
        rows[1]['partido'][1]='2026-12-28'
        text,n = report(rows,{'0':final(0),'1':final(1)},NOW,{},300)
        self.assertIn('[+5.56, +5.56]',text)

    def test_matching_uses_identity(self):
        fields = dict(liga='LaLiga',fecha='2026-12-27',jornada=17,local='A',visita='B')
        v = dict(estimacion=[[1]*10]*2, hasta='2026-12-20',probabilidad=[.4,.3,.3])
        b = dict(id='G',partido=list(fields.values()),V2=v)
        z = dict(**fields,posesion=dict(previsto=[51,49]))
        panel = dict(juegos={'a':dict(**fields,**v)},extras={'b':z})
        with tempfile.TemporaryDirectory() as tmp, patch.object(f,'read',return_value=panel), \
                patch.object(f.r,'lotes',return_value=[Path(tmp)]):
            (Path(tmp)/'actualizacion.json').touch()
            self.assertEqual(f.matching([b])['G'][1][0,10],51)
            z['posesion']['real']=[50,50]
            self.assertFalse(f.matching([b]))
            z['posesion'].pop('real')
            z['local']='C'
            self.assertFalse(f.matching([b]))
