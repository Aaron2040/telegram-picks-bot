"""Comprobaciones de integridad y contabilidad sin repetir el ensayo."""
import csv
import json
import unittest
from .comparar import HERE, s
from .modelo import TARGETS


def read(name):
    with (HERE/name).open(encoding='utf8') as stream:
        return list(csv.DictReader(stream))


class Results(unittest.TestCase):
    def test_hashes(self):
        record=json.loads((HERE/'huellas.json').read_bytes())
        for name,value in record['huellas'].items():
            self.assertEqual(s.digest(HERE/name),value)
        self.assertEqual(s.digest(s.HERE/'huellas.json'),record['referencia_x73'])
        pred=s.PRIVATE.parent/'control-x73c'/'medias.npz'
        if pred.exists():
            self.assertEqual(s.digest(pred),record['previsiones_privadas'])

    def test_leagues(self):
        rows=read('comparacion.csv')
        for total in [r for r in rows if r['liga']=='Total']:
            parts=[r for r in rows if r['liga']!='Total' and
                   r['objetivo']==total['objetivo'] and r['grupo']==total['grupo']]
            self.assertEqual(len({r['liga'] for r in parts}),10)
            for k in ('partidos','observaciones','aciertos_v2','aciertos_c1',
                      'ganados','perdidos','mas','igual','menos'):
                self.assertEqual(int(total[k]),sum(int(x[k]) for x in parts))
            self.assertEqual(int(total['ganados'])-int(total['perdidos']),
                             int(total['aciertos_c1'])-int(total['aciertos_v2']))
            self.assertEqual(sum(int(total[k]) for k in ('mas','igual','menos')),int(total['partidos']))
            self.assertAlmostEqual(float(total['delta']),float(total['c1'])-float(total['v2']))

    def test_specialist_delta(self):
        rows=read('comparacion.csv')
        fields=read('especialistas.csv')
        for row in rows:
            if row['grupo']!='todos':
                continue
            k=row['liga']
            detail=[r for r in fields if r['liga']==k and r['grupo']=='todos' and r['metrica']=='exactos']
            self.assertEqual({r['objetivo'] for r in detail},set(TARGETS))
            self.assertEqual(sum(int(r['aciertos_c1'])-int(r['aciertos_base']) for r in detail),
                             int(row['aciertos_c1'])-int(row['aciertos_v2']))
            factor=18 if row['objetivo']=='nueve' else 8
            self.assertEqual(int(row['observaciones']),factor*int(row['partidos']))
