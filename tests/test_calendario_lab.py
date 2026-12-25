"""Historial privado de la temporada. Evita duplicados y fugas de datos al selector."""
from collections import defaultdict
import unittest
from tools import admin_lab as lab


class TestCalendarioLab(unittest.TestCase):
    def test_season(self):
        path=lab.snapshot()
        if not path.exists():
            self.skipTest('No hay datos de temporada locales')
        user={'id':71}
        panel=lab.payload('/modelo/datos',user,71)
        self.assertNotIn('historial',panel)
        current=panel['games']
        history=panel['calendario']
        matches=current+history
        dates=defaultdict(set)
        ids=set()
        total=0
        for g in matches:
            key=tuple(g[k] for k in ('fecha','liga','local','visita'))
            self.assertNotIn(key,ids)
            ids.add(key)
            if g['real'] is not None:
                total+=1
                dates[g['liga']].add(g['jornada'])
        self.assertEqual(total,panel['count'])
        self.assertTrue(dates)
        for weeks in dates.values():
            self.assertIn(1,weeks)
        lookup=lab.archive(path,path.stat().st_mtime_ns)[1]
        for summary in history:
            self.assertNotIn('players',summary)
            self.assertNotIn('mezcla',summary)
            game=lookup[summary['key']]
            if summary['sinPrevia']:
                self.assertNotIn('estimacion',game)
                continue
            self.assertGreater(summary['jornada'],1)
            self.assertLess(game['hasta'],game['fecha'])
            self.assertEqual(len(game['marcadores']+game['alternativas']),8)
        for key in ('r','s'):
            item=next((r for r in history if r['key'].startswith(key)),None)
            if not item:continue
            url='/modelo/partido/'+item['key']
            with self.assertRaises(ValueError):
                lab.payload(url,{'id':72},71)
            result=lab.payload(url,user,71)
            self.assertNotIn('players',result)
            self.assertEqual(len(result['real'][0]),10)
            if key=='s':
                self.assertEqual(len(result['intervalo'][0]),10)
                for entry in result['marcadores']+result['alternativas']:
                    data=lab.payload('/modelo/escena/'+item['key']+'/'+str(entry['escenario']),user,71)
                    self.assertEqual([v[0] for v in data['counts']],[entry['local'],entry['visita']])
        with self.assertRaises(ValueError):
            lab.payload('/modelo/partido/'+current[0]['key'],user,71)
