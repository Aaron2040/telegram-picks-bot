import unittest
from . import protocolo as p
class TestProtocol(unittest.TestCase):
    def test_gates(self):
        x=[dict(id=i,fecha=str(i//10),dif=-.03,top=0) for i in range(300)]
        self.assertEqual(p.verdict(x[:-1])['estado'],'pendiente')
        self.assertEqual(p.verdict(x)['estado'],'apto para revisión')
        x[0]['top']=-1
        self.assertEqual(p.verdict(x)['estado'],'descartado')
        with self.assertRaises(ValueError):p.verdict(x+x)
    def test_clusters(self):
        x=[dict(id=i,fecha=str(i//150),dif=-.3 if i<150 else .1,top=0) for i in range(300)]
        self.assertEqual(p.filter1(x),'retador')
        self.assertEqual(p.verdict(x)['estado'],'descartado')
        self.assertEqual(p.filter1(x[150:]),'descartado')
    def test_order(self):
        with self.assertRaises(ValueError):p.authorize('B',[])
        items=[dict(id=x,estado='retador') for x in 'ABC']
        with self.assertRaises(ValueError):p.authorize('D',items)
        with self.assertRaises(ValueError):p.authorize('E',[dict(id=x,estado='descartado') for x in 'ABCD'],299)
        with self.assertRaises(ValueError):p.authorize('A',items)
