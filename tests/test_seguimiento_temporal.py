import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np
from modelo_europa import seguimiento as s


def projection(p=(.2,.3,.5)):
    return dict(probabilidad=list(p), marcadores=[dict(local=a, visita=b)
                for a,b in ((0,1),(1,1),(1,2),(2,2))], estimacion=[[.6,3],[1.4,6]])


class SeguimientoTemporal(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        self.rows=[]
        self.a=SimpleNamespace(OUT=root/'temporada_demo.json', SEASON='demo',
            TODAY=date(2026,8,11), FOLDERS={'f':'L'}, read=lambda f,k:self.rows,
            values=lambda r:np.array(r[1]),identity=lambda f,r:r[0],
            result=lambda goals:int(np.sign(goals[1]-goals[0]))+1,
            matchkey=lambda g:('L',g['fecha'],g['local'],'V'))
        self.ledger=root/'seguimiento_demo.json'

    def game(self, team='H', day='2026-08-12'):
        return dict(fecha=day, local=team, real=None, base=projection(),
                    **projection(), **{k:projection() for k in s.EXTRA})

    def record(self,*games):
        out=dict(games=list(games), ajuste_marcador={'goles':True})
        s.record(self.a,out)
        return out['seguimiento']

    def test_freeze_and_utc(self):
        g=self.game()
        self.record(g)
        data=self.ledger.read_bytes()
        item=next(iter(json.loads(data).values()))
        for m in ('ajustado','original',*s.EXTRA):
            self.assertEqual(item[m]['probs'],[.2,.3,.5])
            self.assertEqual(datetime.fromisoformat(item[m]['guardado']).utcoffset(),timedelta(0))
        g.update(projection((.8,.1,.1)))
        g['movil']=projection((.6,.3,.1))
        self.record(g)
        self.assertEqual(data,self.ledger.read_bytes())

    def test_backfill_never_rewrites_existing_fields_or_finished(self):
        g=self.game()
        self.record(g)
        data=json.loads(self.ledger.read_bytes())
        item=next(iter(data.values()))
        for k in ('probs','guardado'):
            del item['original'][k]
        self.ledger.write_text(json.dumps(data))
        g['base']=projection((.9,.06,.04))
        self.record(g)
        data=json.loads(self.ledger.read_bytes())
        updated=next(iter(data.values()))
        self.assertEqual(updated['original']['probs'],[.9,.06,.04])
        self.assertEqual(updated['original']['sign'],2)
        del updated['copas']['probs']
        self.ledger.write_text(json.dumps(data))
        self.a.TODAY=date(2026,8,12)
        self.record(g,self.game('future-final','2026-08-14')|dict(real=[[1],[1]]))
        self.a.TODAY=date(2026,8,13)
        self.rows.append((('2026-08-12','H','V'),[[0,3],[1,6]]))
        m=self.record(g)
        self.assertEqual(json.loads(self.ledger.read_bytes()).popitem()[1].get('copas'),updated['copas'])
        self.assertEqual(m['copas']['n'],1)
        self.assertIsNone(m['copas']['logloss'])
        self.assertEqual(m['comunes']['n'],0)
        self.assertEqual(len(json.loads(self.ledger.read_bytes())),1)

    def test_metrics_by_model_and_paired(self):
        first, second = self.game(), self.game('H2')
        second.pop('movil')
        self.record(first,second)
        self.a.TODAY=date(2026,8,13)
        self.rows.extend([(('2026-08-12','H','V'),[[0,4],[1,8]]),
                          (('2026-08-12','H2','V'),[[2,6],[2,7]])])
        m=self.record()
        self.assertEqual(m['n'],2)
        self.assertEqual(m['original'],m['nuevo'])
        self.assertEqual(m['original']['top3'],1)
        self.assertEqual(m['movil']['n'],1)
        self.assertEqual(m['comunes']['n'],1)
        for model in ('original','nuevo',*s.EXTRA):
            c=m['comunes'][model]
            self.assertEqual([c[k] for k in ('n','top1','top3','signo','n_probs')],[1]*5)
            self.assertEqual(c['mae'],[1,3])
            self.assertAlmostEqual(c['logloss'],-math.log(.5))
            self.assertAlmostEqual(c['rps'],(.2**2+.5**2)/2)
        self.assertAlmostEqual(m['nuevo']['logloss'],-math.log(.5*.3)/2)
        self.assertAlmostEqual(m['nuevo']['rps'],.145)

    def test_trial_ledger_isolated(self):
        self.a.OUT=self.a.OUT.with_name('candidato_demo.json')
        self.record(self.game())
        self.assertFalse(self.ledger.exists())
        self.assertTrue(self.ledger.with_suffix('.candidato.json').exists())

    def test_no_probabilities_for_invalid_or_recorded_results(self):
        self.rows.append((('2026-08-12','H','V'),[[1,6],[2,7]]))
        bad=self.game('H2')
        bad['duelo']=projection((0,0,0))
        self.record(self.game(),bad)
        data=json.loads(self.ledger.read_bytes())
        self.assertEqual(len(data),1)
        self.assertNotIn('duelo',next(iter(data.values())))

if __name__=='__main__':
    unittest.main()
