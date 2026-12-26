"""Solo desarrollo. No descubrir ni ejecutar el inventario de la fase 0 anterior."""
import unittest
from datetime import date, timedelta
from copy import deepcopy
from unittest.mock import patch
import tempfile
from pathlib import Path

from . import congelar as lock
from . import entrenar as fit
from .entrenar import cov, glm, np, json
from .cobertura import d


class Controles(unittest.TestCase):
    def test_anios_permitidos(self):
        self.assertEqual(d.YEARS,(2023,2024))
        with self.assertRaises(ValueError):
            d.check_year(2099)
        with self.assertRaises(ValueError):
            next(glm.train([dict(y=2024)],'goles',[]))

    def test_filtro_antes_de_estadisticas(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'demo.csv'
            path.write_text('year,x\n2099\n2023,8\n2010\n',encoding='utf8')
            self.assertEqual(list(d.filtered(path,'year',{'2023','2024'},['x'])),[{'x':'8'}])

    def test_lag_31_dias(self):
        g = dict(actual={'goles':(1,0)},chance=(1,2,10,12))
        self.assertNotIn('ocasiones',cov.club([(g,0,n) for n in [30,34,37]],0))
        self.assertIn('ocasiones',cov.club([(g,0,n) for n in [31,34,37]],0))

    def test_misma_fecha_y_futuro(self):
        t=date(2024,3,10)
        games=[dict(day=t+timedelta(days=i),teams=('a','b'),lg='ENG',
                    actual={'goles':(2,1)},carga=(0,0)) for i in [-8,-6,-4,0,0,1]]
        other=deepcopy(games)
        other[3]['actual']['goles']=(11,0)
        cov.prepare(games)
        cov.prepare(other)
        self.assertEqual([g['features'] for g in games[:5]],[g['features'] for g in other[:5]])
        self.assertNotEqual(games[-1]['features'],other[-1]['features'])

    def test_exacto_y_signo(self):
        rates=np.array([[1.2,1.3],[.2,.2],[3.1,.8]])
        obs=np.array([[1,1],[0,0],[3,0]])
        out=glm.score_metrics(rates,obs)
        self.assertEqual(out['marcador']['top1'],3)
        # El primero favorece al visitante en 1X2 aunque el marcador modal es 1-1.
        # Con tasas de 0,2 domina el empate y con 3,1 frente a 0,8 domina el local.
        self.assertEqual(out['signo']['aciertos'],2)
        expected=[]
        for (a,b),(h,v) in zip(rates,obs):
            from math import factorial,exp
            mass=sum(exp(-a-b)*a**i*b**j/(factorial(i)*factorial(j))
                     for i in range(32) for j in range(32) if np.sign(i-j)==np.sign(h-v))
            expected.append(-np.log(mass))
        self.assertAlmostEqual(out['signo']['logloss'],np.mean(expected),places=12)
        self.assertTrue(0<=out['signo']['rps']<=1)

    def test_ventana_europea(self):
        ref=date(2024,1,16)
        self.assertEqual([day for day in [-16,-15,-14,-1,0,1]
            if d.in_window(ref,ref+timedelta(days=day))],[-14,-1])

    def test_falta_de_calendario_no_es_cero(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(d,'CACHE',Path(tmp)):
            with self.assertRaises(FileNotFoundError):
                d.european([])

    def test_inmutabilidad(self):
        lock.verify()
        with self.assertRaises(FileExistsError):
            lock.freeze()

    def test_factores_por_rama(self):
        for name in fit.MODELS:
            pack=json.loads((fit.FROZEN/(name+'.json')).read_bytes())
            self.assertEqual(len(pack['seleccion']),10)
            for key in pack['seleccion'].values():
                model=pack['componentes'][key]
                self.assertEqual('carga' in model['bloques'],name=='X1b')
                self.assertNotIn('ocasiones',model['bloques'])
                self.assertTrue(np.isfinite(model['coef']).all())
                self.assertIn(model['lambda_l2'],glm.GRID)

    def test_ajuste_regenerable(self):
        agg=json.loads((fit.FROZEN/'ajuste.json').read_bytes())
        for name in fit.MODELS:
            for task,z in agg.items():
                report=z['modelos'][name]
                self.assertAlmostEqual(min(report['candidatos'].values()),
                                       report['candidatos'][str(report['lambda_l2'])],places=11)


@unittest.skipUnless((d.src.DATA/'footballdata/2324/E0.csv').exists() and
                     (d.CACHE/'2023-24-cl.txt').exists(),'requiere insumos locales')
class Reproduccion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.meta=cov.audit()

    def test_calendarios_y_evidencia(self):
        self.assertEqual(sum(v['partidos'] for v in self.meta['calendarios'].values()),938)
        self.assertEqual(self.meta['con_carga'],{'2023':698,'2024':800})
        self.assertFalse(self.meta['soporte']['ocasiones']['global_ok'])
        self.assertEqual({g['y'] for g in self.rows},{2023,2024})

    def test_coeficientes_guardados(self):
        report=json.loads((fit.FROZEN/'ajuste.json').read_bytes())
        for name in fit.MODELS:
            pack=json.loads((fit.FROZEN/(name+'.json')).read_bytes())
            for task,case in report.items():
                k = 'goles' if task in ('signo','marcador') else task
                games=[g for g in self.rows if g['y']==2024 and k in g['actual']
                       and g['lg'] in self.meta['rutas'][k]['nucleo']]
                self.assertEqual(fit.digest([[g['lg'],g['day'].isoformat(),g['teams']] for g in games]),
                                 case['muestra'])
                pred,mask=fit.replay(pack,task,games)
                obs=np.array([g['actual'][k] for g in games])
                scores=glm.measure(k,pred,obs)[task]
                for key,x in scores.items():
                    self.assertAlmostEqual(x,case['modelos'][name]['ajuste'][key],places=11)
                if k=='posesion':
                    self.assertTrue(np.allclose(pred.sum(1),100.))
                if name!='nucleo':
                    self.assertEqual(mask.sum(),case['con_bloque'])
                    baseline=glm.predict(pack['componentes'][pack['respaldo'][task]],games)
                    self.assertTrue(np.array_equal(pred[~mask],baseline[~mask]))


if __name__=='__main__':
    unittest.main()
