import csv
import unittest
from .contraste import ROOT, bootstrap, pairs, match, REPS


class Contrast(unittest.TestCase):
    def test_paired_dates(self):
        result, = bootstrap(['a','a','b'], {'signo': [(0,1),(1,0),(0,1)]})
        self.assertEqual(result['fechas'], 2)
        self.assertEqual(result['remuestreos'], 10000)
        self.assertAlmostEqual(result['delta'], 1/3)
        self.assertEqual((result['ic025'], result['ic975']), (0, 1))

    def test_missing_pair(self):
        g = dict(y=2024, lg='A', day='2024-10-04', teams=['l','v'])
        row = dict(partido=match(g), modo='rodante', modelo='nucleo', liga='A', fecha=g['day'])
        for rows in ([row], [row, row]):
            with self.assertRaises(ValueError):
                list(pairs(rows, [g]))

    def test_published_metrics(self):
        with (ROOT/'seleccion.csv').open(encoding='utf8') as f:
            frozen = {(r['nombre'],r['objetivo']):r for r in csv.DictReader(f) if r['modo']=='rodante'}
        with (ROOT/'rodantes.csv').open(encoding='utf8') as f:
            output = list(csv.DictReader(f))
        self.assertEqual(len(output),22)
        for row in output:
            k = row['metrica']
            field, target = (k.split('_',1) if k.startswith(('MAE_', 'exactos_')) else (k,'goles'))
            self.assertEqual(int(row['remuestreos']), REPS)
            self.assertAlmostEqual(float(row['X1a'])-float(row['nucleo']), float(row['delta']))
            for model in ('nucleo','X1a'):
                old = frozen[model,target]
                self.assertEqual(row['n'],old['n'])
                n = int(row['n'])
                divisor = 2*n if field=='exactos' else n if field in ('signo','principal','top3') else 1
                self.assertAlmostEqual(float(row[model]),float(old[field.lower()])/divisor)
