import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from tools import market_demo as demo


class DemoTest(unittest.TestCase):
    def test_orders(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(demo, "DB", Path(temp)/"test.db"):
            demo.setup()

            def call(action="view", uid="pe", event="live", **kw):
                return demo.simulate(dict(action=action, uid=uid, event=event, **kw))

            for scenario in demo.STATES[1:]:
                version = call("change",scenario="open")["version"]
                call("change",scenario=scenario)
                self.assertEqual(call("buy",version=version)["balance"],10)
            version = call("change",scenario="open")["version"]
            with ThreadPoolExecutor(8) as pool:
                results=list(pool.map(lambda _:call("buy",version=version),range(20)))
            self.assertTrue(all(row["balance"]==5 and len(row["history"])==1 for row in results))
            self.assertIsNone(call(uid="mx")["tip"])
            self.assertIsNone(call(event="pre")["tip"])
            self.assertFalse(call("buy",uid="es",version=version)["history"])
            self.assertTrue(call(uid="es")["tip"])

