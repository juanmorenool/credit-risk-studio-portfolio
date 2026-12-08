import unittest
from creditstudio.comparison import Policy, compare
from creditstudio.data import AS_OF, demo
from creditstudio.model import MODELS, score
from creditstudio.products import PRODUCTS


class TestComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        h, a = demo()
        cls.apps, *_ = score(PRODUCTS['personal'], h, a, AS_OF)

    def test_same_applicant_pool_and_balanced_loss_bridge(self):
        df,s,b = compare(self.apps, MODELS[0], .55, 1.6, .10,
                         Policy(.12), Policy(.18,'High debt burden',.12))
        self.assertEqual(df.applications.tolist(),[2200,2200])
        self.assertEqual(df.approvals.tolist(),[973,1381])
        self.assertAlmostEqual(b['net_cop'], b['exposure_effect_cop']+b['loss_rate_effect_cop'], places=5)
        self.assertTrue(df.set_index('policy').stress_loss_cop.round().equals(s.groupby('policy').stress_el.sum().round()))

    def test_same_policy_zero_change(self):
        df,_,b = compare(self.apps, MODELS[0], .55, 1.6, .10, Policy(.18), Policy(.18))
        self.assertEqual(df.approvals.nunique(),1)
        self.assertTrue(all(v==0 for v in b.values()))

    def test_zero_approvals_does_not_imply_zero_loss_rate(self):
        df,_,b = compare(self.apps, MODELS[0], .55, 1.6, .10, Policy(0), Policy(.18))
        self.assertIsNone(b)
        self.assertTrue(df.stress_loss_rate.isna().iloc[0])
