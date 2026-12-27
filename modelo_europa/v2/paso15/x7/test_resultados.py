"""Auditar las salidas agregadas y las huellas sin volver a entrenar ni pronosticar."""
import csv
import json
import unittest
from .ajustar import HERE, PARAM, code, fingerprint
from .comparar import MODELS, PRIVATE


class Results(unittest.TestCase):
    def test_freeze(self):
        record = json.loads((HERE/'huellas.json').read_bytes())
        for k,name in [('resumen','comparacion.csv'),('empates','empates.csv'),
                       ('evaluador','comparar.py'),('ajuste','ajuste.json')]:
            self.assertEqual(record[k],code(name))
        cfg = json.loads(PARAM.read_bytes())
        self.assertLess(cfg['utc'],record['utc'])
        for file, digest in cfg['huellas'].items():
            self.assertEqual(code(file),digest)

    def test_breakdown(self):
        with (HERE/'comparacion.csv').open(encoding='utf8') as f:
            rows = list(csv.DictReader(f))
        with (HERE/'empates.csv').open(encoding='utf8') as f:
            draws = list(csv.DictReader(f))
        for model in MODELS[1:]:
            for k in ('signo','principal','top3','logloss','loss_marcador','Brier_X','prob_X','RPS'):
                matches=[row for row in rows if row['modelo']==model and row['metrica']==k]
                all_rows, = [row for row in matches if row['liga']=='Total']
                leagues=[row for row in matches if row['liga']!='Total']
                self.assertEqual(len({row['liga'] for row in leagues}),10)
                self.assertEqual(sum(int(row['n']) for row in leagues),1320)
                self.assertEqual(sum(int(row['empates']) for row in leagues),307)
                self.assertEqual(int(all_rows['remuestreos_validos']),10000)
                for side in ('V2','retador','delta'):
                    value=sum(int(row['n'])*float(row[side]) for row in leagues)/1320
                    self.assertAlmostEqual(value,float(all_rows[side]))
            x, = [row for row in rows if row['modelo']==model and row['liga']=='Total'
                  and row['metrica']=='top3_en_X']
            for name, field in (('V2','V2'),(model,'retador')):
                hits=sum(int(row['aciertos']) for row in draws if row['modelo']==name)
                self.assertEqual(hits,round(307*float(x[field])))

    def test_private_if_available(self):
        path=PRIVATE/'comparacion.json'
        if not path.is_file():
            self.skipTest('Detalle no publicado')
        rows=json.loads(path.read_bytes())
        self.assertEqual(fingerprint(rows),json.loads((HERE/'huellas.json').read_bytes())['predicciones'])
        self.assertEqual(len({x['partido'] for x in rows}),1320)
        for row in rows:
            self.assertLess(row['corte_base'],row['fecha'])
            for model in MODELS:
                self.assertAlmostEqual(sum(row[model]['p']),1.)
                self.assertEqual(len(set(map(tuple,row[model]['top']))),3)
