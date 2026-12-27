"""Conciliación de las tablas congeladas, sin recalcular ni seleccionar parámetros."""
import csv
import unittest
from . import especialistas as s


class TestResultados(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (s.HERE/'comparacion.csv').open(encoding='utf8') as stream:
            cls.rows=list(csv.DictReader(stream))

    def test_por_liga(self):
        for x in self.rows:
            if x['liga']!='Total' or x['grupo']!='todos':
                continue
            local=[r for r in self.rows if r['objetivo']==x['objetivo'] and
                   r['liga']!='Total' and r['metrica']==x['metrica'] and r['grupo']=='todos']
            n=int(x['partidos'])
            self.assertEqual(n,sum(int(r['partidos']) for r in local))
            self.assertEqual(int(x['aplicados']),sum(int(r['aplicados']) for r in local))
            for k in ('base','x73','delta'):
                self.assertAlmostEqual(float(x[k]),sum(float(r[k])*int(r['partidos']) for r in local)/n)
            if x['metrica']=='exactos':
                for k in ('aciertos_base','aciertos_x73'):
                    self.assertEqual(int(x[k]),sum(int(r[k]) for r in local))

    def test_conjunto(self):
        scores={r['objetivo']:r for r in self.rows if r['liga']=='Total' and
                r['grupo']=='todos' and r['metrica']=='exactos'}
        self.assertEqual(set(scores),set(s.FIELDS)|{'nueve'})
        for key in ('aciertos_base','aciertos_x73','observaciones'):
            self.assertEqual(int(scores['nueve'][key]),sum(int(scores[s.FIELDS[j]][key]) for j in s.CORE))
        for name in ('goles','expulsiones'):
            self.assertEqual(scores[name]['base'],scores[name]['x73'])
        self.assertEqual(int(scores['nueve']['observaciones']),1320*18)

    def test_respaldo(self):
        for j in s.ROLL:
            rows={r['grupo']:r for r in self.rows if r['liga']=='Total' and
                  r['objetivo']==s.FIELDS[j] and r['metrica']=='exactos'}
            self.assertEqual(rows['aplicado']['partidos'],rows['todos']['aplicados'])
            def gain(r):
                return int(r['aciertos_x73'])-int(r['aciertos_base'])
            self.assertEqual(gain(rows['aplicado']),gain(rows['todos']))

    def test_intervalos(self):
        for r in self.rows:
            self.assertAlmostEqual(float(r['delta']),float(r['x73'])-float(r['base']))
            self.assertLessEqual(float(r['ic025']),float(r['ic975']))
            self.assertTrue(1<=int(r['fechas'])<=int(r['partidos']))
