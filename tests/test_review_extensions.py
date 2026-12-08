import unittest

import numpy as np
import pandas as pd

from creditstudio.calibration import diagnostics, sensitivity, shift_odds
from creditstudio.comparison import Policy, compare, incremental
from creditstudio.data import AS_OF, demo
from creditstudio.model import MODELS, score
from creditstudio.products import PRODUCTS


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        h, a = demo()
        cls.apps, _, cls.points, cls.splits = score(PRODUCTS['personal'],h,a,AS_OF)
        cls.shared = (cls.apps, MODELS[0], .55, 1.6, .10)
        cls.first, cls.second = Policy(.12), Policy(.18,'High debt burden',.12)

    def test_same_scores_at_unit_odds_and_probability_boundaries(self):
        p=np.array([0., .1, .5, .9, 1.])
        np.testing.assert_array_equal(shift_odds(p,1.),p)
        np.testing.assert_allclose(shift_odds(p,2.),[0.,2/11,2/3,18/19,1.])
        with self.assertRaises(ValueError):
            shift_odds([.01],.9)

    def test_held_out_calibration_is_diagnostic(self):
        points=self.points.copy()
        d=diagnostics(points,.179365)
        self.assertTrue(np.isfinite(d.calibration_slope).all())
        self.assertTrue((d.calibration_in_large_log_odds>0).all())
        np.testing.assert_allclose(d.observed_minus_predicted,d.test_observed-d.test_mean_pd)
        pd.testing.assert_frame_equal(points,self.points)

    def test_adverse_revaluation_does_not_imply_reselection(self):
        base,_,_=compare(*self.shared,self.first,self.second)
        s=sensitivity(*self.shared,self.first,self.second)
        np.testing.assert_allclose(s[s.pd_odds_multiplier.eq(1)].stress_loss_cop,base.stress_loss_cop)
        for _,group in s.groupby('policy'):
            self.assertTrue(group.approvals.is_monotonic_decreasing)
            self.assertTrue(group.fixed_book_stress_loss_cop.is_monotonic_increasing)
            self.assertTrue(group.fixed_book_stress_loss_cop.ge(group.stress_loss_cop).all())

    def test_symmetric_bridge_and_inverse_reconcile(self):
        _,_,b=compare(*self.shared,self.first,self.second)
        _,_,reverse=compare(*self.shared,self.second,self.first)
        for left,right in [('exposure_effect_cop','loss_rate_effect_cop'),
                           ('b_reference_exposure_cop','b_reference_loss_rate_cop'),
                           ('symmetric_exposure_cop','symmetric_loss_rate_cop')]:
            self.assertAlmostEqual(b[left]+b[right],b['net_cop'],places=5)
        self.assertAlmostEqual(b['symmetric_exposure_cop'],-reverse['symmetric_exposure_cop'],places=5)

    def test_switch_membership_reconciles_nested_and_crossing_policies(self):
        for second in [self.second, Policy(.18,'High debt burden',.08)]:
            t,g=incremental(*self.shared,self.first,second)
            df,_,b=compare(*self.shared,self.first,second)
            self.assertEqual(int(t.iloc[0].applications-t.iloc[1].applications),int(df.iloc[1].approvals-df.iloc[0].approvals))
            self.assertAlmostEqual(t.iloc[0].stress_loss_cop-t.iloc[1].stress_loss_cop,b['net_cop'],places=5)
            self.assertEqual(g.applications.sum(),t.applications.sum())
        t,_=incremental(*self.shared,self.first,self.second)
        self.assertEqual(t.applications.tolist(),[408,0])
        self.assertAlmostEqual(t.iloc[0].stress_loss_per_peso,.14024,places=5)
