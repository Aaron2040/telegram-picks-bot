import unittest
from unittest.mock import patch

import numpy as np
from . import informe as rep, seguimiento as follow
from .. import protocolo


class Criterio(unittest.TestCase):
    def test_three_slots(self):
        self.assertEqual(follow.SLOTS, ['R1.1','M1','X7.3-C1'])
        follow.guard({'X5.1':'pausado','X7.3-C1':'retador'})
        with self.assertRaises(ValueError):
            follow.guard({'X5.1':'retador'})
        with patch.object(protocolo,'reserved',return_value=True):
            with self.assertRaisesRegex(ValueError,'Tres plazas'):
                protocolo.authorize('A',[])

    def test_paused_x5(self):
        x5 = follow.x5
        with patch.object(protocolo.r,'records',return_value=[dict(id='X7.3-C1',estado='retador')]), \
                patch.object(protocolo,'history',return_value=[]), patch.object(x5,'paired') as paired:
            with self.assertRaisesRegex(ValueError,'tres retadores'):
                x5.pending()
            paired.assert_not_called()

    def test_strict(self):
        dates = np.arange(300)//10
        delta = np.ones(300)
        errors = dict.fromkeys(rep.INDICES,0.)
        for bound in [-1.,0.]:
            self.assertIn('No cumple',rep.decision(delta,bound,errors,dates))
        self.assertIn('No cumple',rep.decision(-delta,1.,errors,dates))
        self.assertIn('Pendiente',rep.decision(delta[:-1],1.,errors,dates[:-1]))
        self.assertIn('Pendiente',rep.decision(delta,1.,errors,np.zeros(300)))
        self.assertIn('Cumple para revisión manual',rep.decision(delta,1e-9,errors,dates))
        for j in rep.INDICES:
            errors = dict.fromkeys(rep.INDICES,-.2)
            errors[j] = 1e-10
            self.assertIn('No cumple',rep.decision(delta,.4,errors,dates))

    def test_bootstrap_dates(self):
        dates = np.arange(300)//150
        y = np.zeros((300,2,12))
        mu = np.zeros((2,300,2,12))
        mu[0,:150,0,4] = 1
        def compare():
            return rep.statistical_test(mu==0,mu,y,dates)
        verdict,ci = compare()
        self.assertEqual(ci[0],0)
        self.assertIn('No cumple',verdict)
        mu[0,150:,0,4] = 1
        verdict,ci = compare()
        np.testing.assert_allclose(ci,[100/18]*2)
        self.assertIn('Cumple para revisión manual',verdict)
        mu[1,0,0,10] = .01
        verdict,_ = rep.statistical_test(np.floor(mu+.5)==0,mu,y,dates)
        self.assertIn('posesión',verdict)
