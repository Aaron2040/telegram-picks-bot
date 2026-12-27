import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from modelo_europa.v2.paso15 import finales_panel as fp, registro as r
from tools import admin_lab, lab_finales


class Desfase(unittest.TestCase):
    def test_cambio_de_entrega_con_acta_espn_antes_del_historial(self):
        game = dict(liga='Premier League',fecha='2026-12-26',jornada=17,
                    local='Villa',visita='Leeds',key='g101',real=None,players=[],sinPrevia=True)
        gid = r.gid(game)
        start = '2026-12-26T12:30Z'
        base = dict(id=gid,partido=list(r.ident(game)),inicio=start,
                    emitido='2026-12-25T12:00Z',tipo='base')
        now = r.parse('2026-12-30T15:00Z')
        row = dict(event='123',start=start,players=[],stats=[[2]+[1]*9+[55,None],[0]+[1]*9+[45,None]])
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            prev,cur = root/'20261226',root/'20261227'
            store = root/'panel.json'
            def save(path,obj):
                path.write_text(json.dumps(obj),encoding='utf8')
            for folder in (prev,cur):
                folder.mkdir()
                save(folder/'actualizacion.json',{})
                save(folder/'calendario.json',[base['partido']+[start]])
                save(folder/'temporada_2627.json',dict(games=[game] if folder==prev else [],
                     historial=[],season='2026/27',size=100000))
            save(store,dict(base=prev.name,rows={gid:row}))
            with patch.object(r,'LOTES',root), patch.object(r,'records',return_value=[base]), \
                    patch.object(r,'now',return_value=now), patch.object(fp,'STORE',store), \
                    patch.object(fp,'LOG',root/'registro.log'), patch.object(lab_finales,'CACHE',store), \
                    patch.object(fp.espn,'CACHE',root/'otras.json'):
                fp.main()
                path = cur/'temporada_2627.json'
                data,_,_ = admin_lab.archive(path,admin_lab.panel_stamp(path))
                self.assertEqual(len(data['games']),1)
                self.assertTrue(data['games'][0]['finalESPN'])
                self.assertEqual([team[0] for team in data['games'][0]['real']],[2,0])
                self.assertEqual(data['count'],1)
                self.assertEqual(json.loads(path.read_bytes())['games'],[])
                # Cuando llega la fila nacional, sustituye al provisional sin duplicados.
                save(path,dict(games=[],historial=[dict(game,real=[[2],[0]])],season='2026/27',size=100000))
                fp.main()
                data,_,_ = admin_lab.archive(path,admin_lab.panel_stamp(path))
                self.assertEqual(data['games'],[])
                self.assertEqual(len(data['calendario']),1)
                self.assertEqual(data['count'],1)
