from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from .. import registro as r, capas as c
from . import paralelo as p


class RegistroAislado(unittest.TestCase):
    def setUp(self):
        self.date=datetime(2026,10,2,tzinfo=timezone.utc)
        self.key=("L","2026-10-03",4,"A","B")
        self.agenda={self.key:"2026-10-03T17:00:00Z"}
        raw=[.45,.22,.33]
        pred=dict(version="V2-combinada-paso14",hasta="2026-10-01",probabilidad=raw,estimacion=[[1.52],[1.01]],
                  marcadores=[dict(local=a,visita=b) for a,b in c.leading(c.poisson((1.52,1.01)))])
        self.base=dict(id="f",partido=self.key,inicio=self.agenda[self.key],emitido=r.iso(self.date),V2=pred,
                       V2_cal=dict(version="V2-T080",emitido=r.iso(self.date),probabilidad=c.calibrated(raw)))

    def test_append_only(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"r1.jsonl"
            args=(path,{"f":self.base},self.agenda)
            self.assertEqual(p.emit(*args,{"f"},lambda:self.date),0)
            self.assertEqual(p.emit(*args,set(),lambda:self.date),1)
            first=path.read_bytes()
            self.assertEqual(p.emit(*args,set(),lambda:self.date),0)
            self.assertEqual(first,path.read_bytes())
            result=p.assess(r.records(path),args[1],{"f":[1,0]},set(),r.parse("2026-10-05T01:00:00Z"))
            self.assertEqual(result["n"],1)
            self.assertEqual(result["estado"],"pendiente")

    def test_eligibility(self):
        self.assertIsNone(p.build(self.base,{},lambda:self.date))
        for t in ("2026-10-03T01:00:00Z","2026-10-04T00:00:00Z"):
            self.assertIsNone(p.build(self.base,self.agenda,lambda:r.parse(t)))
        trial=p.build(self.base,self.agenda,lambda:self.date)
        self.assertEqual(p.assess([trial],{"f":self.base},{"f":[1,0]},{"f"},self.date)["n"],0)
        with self.assertRaises(ValueError):
            p.assess([trial,trial],{"f":self.base},{},set(),self.date)
