"""Verificación solo con agregados. No lee fuentes ni genera apuestas."""
from pathlib import Path
import csv
from hashlib import sha256
import json
import unittest

ROOT=Path(__file__).resolve().parent
def read(p):
    with p.open(encoding='utf8') as f:return list(csv.DictReader(f))
def key(r):return tuple(r[k] for k in ['regla','metodo','mercado','umbral_pct','universo'])
def digest(p):return sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()

class Resultados(unittest.TestCase):
    def test_cortes(self):
        last=''
        for stage in ['desarrollo','confirmacion','descriptivo']:
            folder=ROOT/stage
            log=json.loads((folder/'cierre.json').read_bytes())
            for name,h in log['tablas'].items():self.assertEqual(h,digest(folder/name))
            for name,h in log['codigo'].items():self.assertEqual(h,digest(ROOT.parent/name))
            self.assertLess(last,log['inicio'])
            self.assertLess(log['inicio'],log['cierre_decisiones_principales'])
            self.assertLess(log['cierre_decisiones_principales'],log['fin'])
            last=log['fin']
            self.assertEqual(log['eleccion'],{'R1':['1X2',5],'R2':None})
            self.assertEqual(log['partidos'],log['finales'])
            if stage=='confirmacion':
                self.assertEqual(log['confirmacion'],{'R1':'no pasa','R2':'inevaluable'})

    def test_identidad_y_agregados(self):
        for path in ROOT.glob('*/medidas.csv'):
            allrows=read(path)
            globales=read(path.with_name('global.csv'))
            self.assertEqual([r for r in allrows if r['liga']=='TOTAL'],globales)
            for r in allrows:
                self.assertEqual(int(r['universo_partidos']),sum(int(r[k]) for k in
                    'sin_ambos_consensos sin_v2 sin_consenso_previo sin_precio_previo shin_previo_invalido bajo_umbral decididas'.split()))
                self.assertEqual(int(r['decididas']),sum(int(r[k]) for k in ('anuladas','pendientes','liquidadas')))
                self.assertEqual(int(r['liquidadas']),int(r['sin_clv'])+int(r['con_clv']))
                self.assertEqual(int(r['sin_clv']),int(r['sin_serie_cierre'])+int(r['sin_shin_cierre']))
                if int(r['liquidadas']):
                    self.assertAlmostEqual(float(r['roi_pct']),100*float(r['saldo_u'])/int(r['liquidadas']))
                    self.assertAlmostEqual(float(r['acierto_pct']),100*int(r['aciertos'])/int(r['liquidadas']))
                else:self.assertEqual(r['roi_pct'],'')
            for r in globales:
                ligas=[x for x in allrows if x['liga']!='TOTAL' and key(x)==key(r)]
                self.assertEqual(len(set(x['liga'] for x in ligas)),10)
                for field in 'universo_partidos decididas liquidadas aciertos saldo_u con_clv sin_clv'.split():
                    self.assertAlmostEqual(float(r[field]),sum(float(x[field]) for x in ligas))
                if int(r['con_clv']):
                    self.assertAlmostEqual(float(r['clv_pct']),sum(int(x['con_clv'])*float(x['clv_pct'] or 0)
                        for x in ligas)/int(r['con_clv']))
                if r['regla']=='R3':
                    self.assertEqual(int(r['liquidadas'])+int(r['bajo_umbral']),1223)
                    main=next(x for x in globales if x['regla']=='R3' and x['metodo']=='avg_prop' and x['umbral_pct']==r['umbral_pct'])
                    for k in ['liquidadas','aciertos','roi_pct','caida_u','saldo_u']:self.assertEqual(r[k],main[k])

    def test_rejilla_y_confirmacion(self):
        g=read(ROOT/'desarrollo'/'rejilla.csv')
        self.assertEqual(len(g),12)
        self.assertEqual(len(set(map(key,g))),12)
        self.assertEqual(sum(int(z['elegida']) for z in g),1)
        self.assertEqual(sum(int(z['elegible']) for z in g),2)
        self.assertEqual(max(int(z['liquidadas']) for z in g if z['regla']=='R2'),139)
        for z in g:self.assertEqual(int(z['liquidadas'])>=300,z['elegible']=='1')
        c=read(ROOT/'confirmacion'/'global.csv')
        self.assertEqual({(r['regla'],r['mercado'],r['umbral_pct']) for r in c},{('R1','1X2','5')})
        self.assertEqual(len(c),8)
        winner=next(r for r in c if r['metodo']=='avg_prop' and r['universo']=='propio')
        self.assertLess(int(winner['liquidadas']),300)
        self.assertLess(float(winner['roi_inf975']),0)

    def test_calibracion(self):
        for p in ROOT.glob('*/calibracion.csv'):
            rows=read(p)
            for r in rows:
                self.assertAlmostEqual(float(r['frecuencia_pct'])-float(r['p_pct']),float(r['brecha_pp']))
                if r['liga']=='TOTAL':
                    keys=('mercado','metodo','signo','tramo')
                    others=[v for v in rows if v['liga']!='TOTAL' and all(v[k]==r[k] for k in keys)]
                    self.assertEqual(int(r['n']),sum(int(v['n']) for v in others))

if __name__=='__main__':unittest.main()
