from pathlib import Path
import csv, json, unittest

class PruebaPaquete(unittest.TestCase):
    def test_mismos_partidos_y_resultados_reproducibles(self):
        folder=Path(__file__).parent
        previous=json.loads((folder.parent/'paso8/resultados/panel.json').read_bytes())
        current=folder/'resultados/panel.json'
        self.assertTrue(current.is_file(),'Falta calcular las probabilidades del paquete')
        data=json.loads(current.read_bytes())
        self.assertEqual(set(previous['juegos']),set(data['juegos']))
        self.assertEqual(previous['extras'],data['extras'])
        with (folder/'resultados/partidos.csv').open(encoding='utf-8-sig') as file:
            scores={(m['fecha'],m['liga'],m['local'],m['visita']):m['final'] for m in csv.DictReader(file,delimiter=';')}
        self.assertEqual(len(scores),1320)
        hits=[0,0,0]
        for key,game in data['juegos'].items():
            base=previous['juegos'][key]
            self.assertEqual(game['equipos'],base['equipos'])
            self.assertLess(game['hasta'],game['fecha'])
            self.assertAlmostEqual(sum(game['probabilidad']),1)
            home,away=game['estimacion']
            for t,rival in [(home,away),(away,home)]:
                self.assertGreaterEqual(t[2],t[0])
                self.assertAlmostEqual(t[9],rival[2]-rival[0])
            outcome=scores.get(tuple(game[i] for i in ('fecha','liga','local','visita')))
            if outcome is None:continue
            labels=[str(p['local'])+'-'+str(p['visita']) for p in game['marcadores']]
            x,y=map(int,outcome.split('-'))
            hits[0]+=outcome==labels[0]
            hits[1]+=outcome in labels[:3]
            hits[2]+=game['probabilidad'].index(max(game['probabilidad']))==(0 if x>y else 1 if x==y else 2)
        self.assertEqual(data['comparacion']['Desde J2']['modelos']['V2'],hits)
        self.assertNotEqual(data['comparacion']['Desde J2']['modelos']['V2'],previous['comparacion']['Desde J2']['modelos']['V2'])

if __name__=='__main__':
    unittest.main()
