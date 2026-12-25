import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from .auto import ciclo, avisos
from . import jornada as j, registro as r, capas
from .r1 import paralelo as p


class Automatizacion(unittest.TestCase):
    def test_recuperacion_turnos(self):
        t=r.now().astimezone().replace(hour=12,minute=8)
        self.assertTrue(ciclo.due(t-timedelta(minutes=9),t))
        self.assertFalse(ciclo.due(t-timedelta(minutes=3),t))

    def test_alarma_solo_privado(self):
        with patch('dotenv.dotenv_values',return_value={'ADMIN_CHAT_ID':'42','TELEGRAM_TOKEN':'prueba'}):
            with patch.object(avisos,'api',return_value={'type':'supergroup','id':42}) as api:
                with self.assertRaises(ValueError):avisos.send('ejemplo')
                self.assertEqual(api.call_count,1)
            with patch.object(avisos,'api',return_value={'type':'private','id':42}) as api:
                avisos.send('ejemplo')
                self.assertEqual(api.call_args.args[1],'sendMessage')
                self.assertEqual(api.call_args.args[2]['chat_id'],42)

    def test_alerta_pendiente(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(avisos,'QUEUE',Path(folder)):
            with patch.object(avisos,'send',side_effect=OSError):
                self.assertFalse(avisos.notify('descarga'))
            with patch.object(avisos,'send') as send:
                avisos.retry()
                avisos.retry()
                self.assertEqual(send.call_count,1)

    def test_fallo_no_publica(self):
        with tempfile.TemporaryDirectory() as d, patch.object(r,'LOTES',Path(d)):
            def ok(tmp):j.save(tmp/'actualizacion.json',{'utc':'primero'})
            prev=j.atomic(r.LOTES,ok)
            def incomplete(tmp):
                j.save(tmp/'actualizacion.json',{'utc':'segundo'})
                r.append(tmp/'r1.jsonl',[{'id':'a'}])
                raise ValueError('corte')
            with self.assertRaises(ValueError):j.atomic(r.LOTES,incomplete)
            self.assertEqual(r.entrega(),prev)
            self.assertEqual(len(r.lotes()),1)

    def test_nueva_emision_pareada(self):
        t=r.parse('2026-12-25T02:00:00Z')
        day='2026-12-26'
        g=dict(fecha=day,liga='Liga',jornada=17,local='L',visita='V',real=None)
        row=dict(estimacion=[[1.2],[1.6]],probabilidad=[.32,.22,.46],hasta='2026-12-22',
                 corte='2026-12-23',marcadores=[dict(local=a,visita=b)
                 for a,b in capas.leading(capas.poisson((1.2,1.6)))])
        g['movil']=row
        sched={r.ident(g):day+'T12:00:00Z'}
        with tempfile.TemporaryDirectory() as folder:
            tmp=Path(folder)
            first=j.prepare([g],{r.ident(g):row},[],sched,tmp,lambda:t)
            bases=r.wide(first)
            self.assertEqual(len(bases),1)
            path=tmp/'r1.jsonl'
            self.assertEqual(p.emit(path,bases,sched,set(),lambda:t),1)
            frozen=path.read_bytes()
            self.assertEqual(p.emit(path,bases,sched,set(),lambda:t),0)
            self.assertEqual(path.read_bytes(),frozen)
            (tmp/'otro').mkdir()
            self.assertEqual(j.prepare([g],{},first,sched,tmp/'otro',lambda:t),[])
            with self.assertRaises(ValueError):
                ciclo.guard_commit(tmp,lambda:t+timedelta(days=1))
            self.assertEqual(p.assess(r.records(path),bases,{r.gid(g):[2,1]},set(),t+timedelta(days=2))['n'],1)

    def test_error_descarga(self):
        with tempfile.TemporaryDirectory() as d, patch.object(r,'REG',Path(d)/'r.jsonl'), \
             patch.object(r,'LOTES',Path(d)/'lotes'),patch.object(ciclo,'retry'), \
             patch.object(ciclo,'download',side_effect=ValueError('fallo')),patch.object(ciclo,'notify') as notice:
            with self.assertRaises(ValueError):ciclo.cycle()
            notice.assert_called_once_with('descarga')
            self.assertIsNone(r.entrega())

    def test_identidad(self):
        g=dict(liga='X',fecha='2026-12-24',jornada=9,local='L',visita='V')
        with self.assertRaises(ValueError):
            ciclo.identity_rows([g,g])

    def test_sin_duplicar_r1(self):
        with tempfile.TemporaryDirectory() as d,patch.object(r,'LOTES',Path(d)),patch.object(p,'FILE',Path(d)/'original.jsonl'):
            r.append(p.FILE,[dict(id='uno')])
            j.atomic(r.LOTES,lambda tmp:r.append(tmp/'r1.jsonl',[dict(id='dos')]))
            self.assertEqual([x['id'] for x in p.registered()],['uno','dos'])
            self.assertEqual(r.records(p.FILE),[dict(id='uno')])

    def test_lanzador_comprobacion(self):
        from . import actualizar
        with patch('sys.argv',['actualizar','--comprobar']),patch.object(actualizar.subprocess,'call',return_value=0) as call:
            self.assertEqual(actualizar.main(),0)
            args=call.call_args.args[0]
            self.assertEqual(args[-1],'--comprobar')
            source=Path(args[-2])
            self.assertEqual(source,Path(__file__).parent/'auto'/'generar.py')
            self.assertTrue(source.is_file())

    def test_descarta_panel_diferente_del_registro(self):
        item=dict(liga='Liga',jornada=2,fecha='2026-12-26',local='A',visita='B',key='g1')
        stamp={'utc':'2026-12-25T02:00:00Z'}
        data=dict(actualizacionV2=stamp,v2Info={'partidos':1})
        scores=[dict(local=1,visita=0,probabilidad=.15)]
        card=dict(estimacion=[[1.3],[1.0]],probabilidad=[.5,.3,.2],marcadores=scores)
        view={'g1':{'v2':dict(card,marcadores=[dict(scores[0],escenario=172)])}}
        bases={r.gid(item):{'V2':card,'V2_cal':{'probabilidad':[.5,.3,.2]}}}
        with tempfile.TemporaryDirectory() as d, patch('tools.admin_lab.archive',return_value=(data,view,{})):
            folder=Path(d)
            for filename in [ciclo.SEASON,'v2.json','actualizacion.json']:
                j.save(folder/filename,stamp)
            ciclo.validate_delivery(folder,bases,[item])
            view['g1']['v2']['probabilidad']=[.2,.3,.5]
            with self.assertRaisesRegex(ValueError,'vista difiere'):
                ciclo.validate_delivery(folder,bases,[item])
