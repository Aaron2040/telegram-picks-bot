import unittest
from modelo_europa import principales as p


def line(stat,side,hits,over=True):
    return dict(stat=stat,side=side,line=2.5,n=100,lineHits=hits,over=over)


class PrincipalPredictions(unittest.TestCase):
    def test_variable_size_and_strongest_per_market(self):
        data=[line(3,2,80),line(3,0,84),line(1,1,70),line(7,1,69),line(5,0,79)]
        best=[e for e in p.rank(data,[.87,.08,.05]) if e['best']]
        self.assertEqual([(e['stat'],e['side']) for e in best],[('doble',0),('1x2',0),(3,0),(5,0),(1,1)])
        weak=[e for e in p.rank([line(4,2,58),line(0,1,54)],[.14,.25,.61]) if e['best']]
        self.assertEqual([e['stat'] for e in weak],['doble','1x2'])
        self.assertTrue(all('option' not in x for x in best+weak))

    def test_probability_rather_than_exact_frequency(self):
        a=dict(line(3,0,88),option=9,hits=7)
        b=dict(line(0,2,62),option=1,hits=40)
        picks=p.rank([a,b],[.18,.71,.11])
        self.assertEqual([x['stat'] for x in picks if x['best']],['doble',3,'1x2'])
        self.assertEqual([x['side'] for x in picks if x['stat']=='1x2' and x['winner']],[1])
        self.assertEqual(len([x for x in picks if x['stat']=='1x2']),3)

    def test_result_is_used_only_when_grading(self):
        options=p.rank([line(0,2,82,False)],[.22,.05,.73])
        rows=[x for x in options if x['best'] and x['stat']!='doble']
        self.assertEqual(p.outcome({},rows[0]),(None,None))
        final={'real':[[0],[2]]}
        self.assertEqual(p.outcome(final,rows[0]),(2,True))
        self.assertEqual(p.outcome(final,rows[1]),(2,True))
        final['real']=[[2],[2]]
        self.assertEqual(p.outcome(final,rows[0]),(4,False))
        self.assertEqual(p.outcome(final,rows[1]),(1,False))
        final['acta']={'differences':[[0,0,'pending']]}
        self.assertEqual(p.outcome(final,rows[0]),(4,None))
        self.assertEqual(options,p.rank([line(0,2,82,False)],[.22,.05,.73]))

    def test_double_chance_and_no_sending_off(self):
        picks=p.rank([line(6,0,99),line(1,2,71)],[.48,.28,.24])
        self.assertFalse(any(x['stat']==6 for x in picks))
        home,away=[x for x in picks if x['stat']=='doble']
        self.assertAlmostEqual(home['prob'],.76)
        self.assertAlmostEqual(away['prob'],.52)
        self.assertTrue(home['best'])
        self.assertFalse(away['best'])
        for a,b in [(1,0),(0,0),(0,2)]:
            g={'real':[[a],[b]]}
            self.assertEqual(p.outcome(g,home)[1],a>=b)
            self.assertEqual(p.outcome(g,away)[1],a<=b)

    def test_highest_is_kept_below_threshold(self):
        picks=p.rank([line(4,2,69),line(0,2,54)],[.31,.32,.37])
        self.assertEqual([e['stat'] for e in picks if e['best']],[4,'doble'])

    def test_only_grades_finished_from_j2(self):
        m=dict(probabilidad=[.23,.27,.50],desglose=[line(6,2,99),line(0,2,73)])
        g=dict(jornada=2,real=[[0],[3]],liga='L',movil=m)
        report=dict(temporada={},ligas={'L':{}},jornadas={'2':{}})
        data=dict(games=[g,dict(g,jornada=1),dict(g,real=None)],validacionMovil=report)
        for _ in range(2):
            p.prepare(data)
            for r in (report['temporada'],report['ligas']['L'],report['jornadas']['2']):
                self.assertEqual(r['principales'],[2,2,0])
                self.assertEqual(r['porMercado'],{'2X':[1,1,0],'0':[1,1,0]})

    def test_throw_in_history_and_missing_events(self):
        rows=[[18,21],[20,19]]*12
        self.assertEqual(p.throw_lines([19,20],rows[:23]),[])
        extra=p.throw_lines([19,20],rows)
        self.assertEqual(len(extra),3)
        self.assertTrue(all(e['n']==24 for e in extra))
        self.assertEqual(p.outcome({'real':[[1],[1]],'bandas':{'real':None}},extra[0]),(None,None))

    def test_throw_in_cutoff(self):
        history=[dict(liga='L',jornada=2,fecha='2026-08-09',bandas={'real':[19,20]}) for i in range(23)]
        target=dict(liga='L',jornada=3,fecha='2026-08-15',bandas={'previsto':[18,22],'real':[8,33]})
        history.append(dict(liga='L',jornada=3,fecha='2026-08-13',bandas={'real':[33,3]}))
        history.append(dict(liga='M',jornada=2,fecha='2026-08-15',bandas={'real':[6,41]}))
        p.prepare({'games':history+[target]})
        self.assertEqual(target['_saques'],[])
