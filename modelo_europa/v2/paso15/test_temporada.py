from . import temporada as s,registro as r
import unittest,tempfile
from pathlib import Path
class TestSeason(unittest.TestCase):
    def setUp(self):
        self.league=dict(pendientes=0,cerrada=True,esperados=1,equipos={'1':'A','2':'B'},
            siguiente={'1':'AA','3':'C'},aliasSiguiente={'1':'A','3':'C'},ascendidos=['3'],descendidos=['2'],
            partidos=[dict(fecha='2027-05-20',localId='1',visitaId='2',goles=[1,0])])
        self.doc=dict(inicioTemporada=2026,fuente='prueba',fuenteSiguiente='prueba',
            cierreUTC='2027-06-01T00:00Z',primeraJornadaUTC='2027-07-22T12:30Z',
            ligas={k:self.league for k in r.FOLDERS.values()})
        self.t=r.parse('2027-07-01T00:00Z')
    def test_guard(self):
        for d in ('2026-12-24T00:00Z','2027-07-22T12:30Z'):
            with self.assertRaises(ValueError):s.validate(self.doc,r.parse(d))
        for change in [dict(esperados=2),dict(pendientes=1),dict(ascendidos=[]),dict(aliasSiguiente={'1':'A','3':'A'})]:
            with self.assertRaises(ValueError):s.validate(dict(self.doc,ligas={lg:self.league|change for lg in self.doc['ligas']}),self.t)
    def test_add_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=s.close(self.doc,Path(tmp),lambda:self.t)
            self.assertTrue((out/'temporada.json').exists())
            with self.assertRaises(FileExistsError):s.close(self.doc,Path(tmp),lambda:self.t)
        self.assertEqual(s.validate(self.doc,self.t)['Premier League']['renombres'],{'1':['A','AA']})
