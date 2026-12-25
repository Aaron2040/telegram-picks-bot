import json,tempfile,unittest
from pathlib import Path
from modelo_europa.contexto import Context
from tools import admin_lab

class TestTemporal(unittest.TestCase):
    def test_publicacion_xg(self):
        with tempfile.TemporaryDirectory() as folder:
            dst=Path(folder)/'complemento_ligas.json'
            dst.write_text(json.dumps({'xg':{'BEL':{'2026-10-01|A|B':
                {'day':'2026-11-04','xg':[.8,1.1],'goals':[1,2]}}}}))
            c=Context('BEL_1',dst.with_name('contexto.json'),[],None)
            r={p+'_'+field:'20' for p in ['home','away'] for field in ['shots','passes','passes_acc','possession']}
            c.add(('2026-10-01','A','B'),dict(r,ft_home='1',ft_away='2'))
            self.assertEqual(c.before('A','2026-11-04')[1]['n'],0)
            self.assertEqual(c.before('B','2026-11-05')[1]['xg'],1.1)
    def test_report_and_player_consistency(self):
        report=json.loads(admin_lab.snapshot().read_bytes())
        if report.get('season')!='2026/27':self.skipTest("Corte 2026/27")
        ev=report['evaluacion']
        self.assertEqual(ev['fijos']['n'],89)
        self.assertEqual(ev['fijos']['original']['top3'],29)
        self.assertEqual(len(ev['cobertura']),10)
        for m in report['games']:
            for side in m['contexto']:
                for k in ('report','published','through','formDate'):
                    if side[k]:self.assertLess(side[k],m['fecha'])
            for name,person,metrics in m['players']:
                for v in metrics:
                    if len(v)==5:
                        self.assertTrue(0<=v[4]<=1)
                        self.assertTrue(v[3]>=0)
                if len(metrics[0])==5:
                    self.assertLessEqual(metrics[1][3],metrics[0][3])
                    self.assertLessEqual(metrics[1][4],metrics[0][4])
        self.assertGreater(report['seguimiento']['guardados'],0)
