import unittest
from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch, Mock

from . import ocho as o


class Eight(unittest.TestCase):
    def setUp(self):
        self.rows = {}
        self.finals = {}
        self.now = datetime(2026,12,27,22,tzinfo=timezone.utc)
        for i in range(8):
            a = [[1]*10+[50] for _ in range(2)]
            b = [s.copy() for s in a]
            for side in range(2):
                for j,n in o.EXPECTED.items():
                    if 2*i+side<n:
                        b[side][j] += (-1 if j==10 and side else 1)
            self.rows[i] = dict(inicio='2026-12-27T19:00Z',base=a,c1=b)
            self.finals[i] = dict(event=i+1,start='2026-12-27T19:00Z',
                                  checked='2026-12-27T21:00Z',stats=b)

    def test_scores(self):
        items = o.differences(self.rows)
        self.assertEqual(len(items),25)
        scores = o.compare(items,self.finals)
        for j,n in o.EXPECTED.items():
            self.assertEqual(scores[j],(n,[0,n],[1,0]))
        self.assertEqual(o.winner(3,3),'empate')
        self.assertEqual(o.winner(0,1,True),'V2')
        self.assertEqual(o.winner(5,6),'C1')

    def test_exact_and_error_are_independent(self):
        a = self.rows[0]['base'][0]
        a[4] = 1.49
        original = self.finals[0]['stats']
        self.finals[0]['stats'] = [list(side) for side in original]
        self.finals[0]['stats'][0][4]=1
        self.finals[0]['stats'][0][7]=None
        self.assertFalse(o.complete(self.rows[0],self.finals[0],self.now))
        self.finals[0]['stats'][0][7]=2
        summary = o.compare(o.differences(self.rows),self.finals)
        self.assertEqual(summary[4][1],[1,6])
        self.assertAlmostEqual(summary[4][2][0],6.49/7)

    def test_wait_retry_and_single_notification(self):
        with TemporaryDirectory() as tmp, patch.object(o,'cohort',return_value=self.rows):
            path = Path(tmp)
            fetch = Mock(return_value={})
            notify = Mock(side_effect=[RuntimeError('offline'),None])
            def run(now=self.now):
                return o.run(path,lambda:now,fetch,notify)
            run(self.now.replace(hour=19))
            fetch.assert_not_called()
            run()
            fetch.return_value = dict(self.finals)
            fetch.return_value.pop(7)
            run()
            notify.assert_not_called()
            fetch.return_value = self.finals
            with self.assertRaises(RuntimeError):
                run()
            fetch.reset_mock()
            run()
            run()
            fetch.assert_not_called()
            self.assertEqual(notify.call_count,2)
            self.assertIn('25/25',notify.call_args.args[0])
            self.assertTrue((path/'primeros_ocho'/'notificado.json').exists())
