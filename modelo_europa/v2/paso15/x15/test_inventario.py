"""Comprobaciones sintéticas del inventario. Ningún cálculo de apuestas."""
from unittest import TestCase
from .inventario import complete, count, eligibility, available, columns

class TestInventario(TestCase):
    def test_dnksolo_cierre(self):
        row={'AvgCH':'2.1','AvgCD':'3','AvgCA':'2.7'}
        q=count([row],'1X2',['Avg'])
        self.assertEqual((q['previa'],q['cierre'],q['ambas']),(0,1,0))
        self.assertEqual(available(set(row),'AH'),[])
        self.assertFalse(eligibility(row,'1X2','Avg'))

    def test_tres_signos_de_una_casa(self):
        self.assertFalse(complete({'B365H':2,'B365D':3,'BWA':4},'B365','1X2',False))

    def test_previa_no_depende_del_cierre_ni_resultado(self):
        row={'Avg>2.5':2,'Avg<2.5':1.9,'AvgC>2.5':2,'AvgC<2.5':1.95,'FTR':'D'}
        self.assertTrue(eligibility(row,'OU25','Avg'))
        for bad in (None,'','nan',1,0,'inf'):
            changed=dict(row,FTR='H',FTHG=99,**{'AvgC>2.5':bad})
            self.assertEqual(count([changed],'OU25',['Avg'])['previa'],1)
            self.assertFalse(eligibility(changed,'OU25','Avg'))

    def test_linea(self):
        row={'AHh':0,'AHCh':-.25,'AvgAHH':1.9,'AvgAHA':2,'AvgCAHH':2,'AvgCAHA':1.9}
        q=count([row],'AH',['Avg'])
        self.assertEqual((q['ambas'],q['cambio_linea'],q['misma_linea']),(1,1,0))
        self.assertFalse(eligibility(row,'AH','Avg'))
        self.assertTrue(eligibility(dict(row,AHCh='0'),'AH','Avg'))
        for x in ('',.1,None):self.assertFalse(complete(dict(row,AHh=x),'Avg','AH',False))

    def test_dos_casas_sin_par(self):
        row={'B365H':2,'B365D':3,'B365A':4,'BWCH':2,'BWCD':3,'BWCA':4}
        self.assertFalse(count([row],'1X2',['B365','BW'])['ambas'])

    def test_media_incompleta(self):
        row={'Avg>2.5':2,'AvgC>2.5':2,'AvgC<2.5':1.95,'Max>2.5':2,'Max<2.5':2.1}
        self.assertFalse(eligibility(row,'OU25','Max'))

    def test_prefijos(self):
        self.assertEqual(columns('PS','AH',True),('PCAHH','PCAHA'))
        self.assertEqual(columns('PS','1X2',False),('PSH','PSD','PSA'))
        self.assertEqual(columns('CL','1X2',True),('CLCH','CLCD','CLCA'))
