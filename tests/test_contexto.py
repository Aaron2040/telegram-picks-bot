import json
import unittest
import tempfile
from pathlib import Path
from modelo_europa.contexto import Context
from tools.admin_lab import ASSETS,UI

class TestContexto(unittest.TestCase):
    def test_files(self):
        logos=[file for path,file in ASSETS.items() if path.startswith('/modelo/leagues/')]
        self.assertEqual(len(logos),10)
        for file in logos:
            self.assertIn((UI/file).read_bytes()[:4],(b'\x89PNG',b'RIFF',b'<svg'))

    def test_before_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'contexto.json'
            file.write_text(json.dumps(dict(reports={
                '2026-10-02':dict(clubs={'A':3}),'2026-10-04':dict(clubs={'A':9})})))
            ctx=Context('ENG_1',file,[],None)
            r={s+'_'+k:v for s in ['home','away'] for k,v in
               [('passes',400),('passes_acc',360),('shots',12),('possession',50)]}
            ctx.add(('2026-10-01','A','B'),dict(r,home_xg='1.9',away_xg='0.3'))
            h=ctx.before('A','2026-10-04')[1]
            self.assertEqual(h['injured'],3)
            self.assertEqual(h['xg'],1.9)
            self.assertEqual(ctx.before('B','2026-10-04')[1]['xg'],.3)
            self.assertIsNone(ctx.before('B','2026-10-04')[1]['injured'])
            self.assertIsNone(ctx.before('A','2026-10-15')[1]['injured'])
            self.assertIsNone(ctx.before('A','2026-12-20')[1]['xg'])
            with self.assertRaises(AssertionError):ctx.before('A','2026-10-01')
