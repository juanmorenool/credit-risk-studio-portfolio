import unittest
import numpy as np
import pandas as pd
from creditstudio.data import AS_OF, demo, cohort_matrix, historical_summary
from creditstudio.model import MODELS, mature_labels, time_splits, score, calibration_points
from creditstudio.policy import apply_policy, by_segment, totals
from creditstudio.products import OUTCOME, PRODUCTS, validate

def alternate(key):
    hist,apps=demo(per_month=45)
    for v in (hist,apps):
        v['monthly_revenue_cop']=v.monthly_income_cop*6
        v['debt_service_coverage']=1/(v.debt_service_ratio+.2)
        v['business_age_months']=v.credit_history_months+12
        v['drawn_cop']=v.principal_cop*.4
        v['limit_cop']=v.principal_cop*.75
    p=PRODUCTS[key]
    return p,hist[[*p.columns,OUTCOME]],apps[list(p.columns)]

class TestDemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h,cls.a=demo()
        cls.p=PRODUCTS['personal']
        cls.app,cls.metrics,cls.points,cls.splits=score(cls.p,cls.h,cls.a,AS_OF)

    def test_cohorts_respect_cutoff(self):
        m=cohort_matrix(self.h,AS_OF)
        invisible=(pd.PeriodIndex(m.cohort,freq='M').asi8 + m.mob.to_numpy() > AS_OF.to_period('M').ordinal)
        self.assertFalse(invisible.any())
        self.assertTrue(m.groupby('cohort').rate.apply(lambda x:x.is_monotonic_increasing).all())
        self.assertEqual(historical_summary(self.h,AS_OF)['all'],18900)

    def test_outcomes_follow_horizon(self):
        h=pd.DataFrame({'origin_month':pd.to_datetime(['2024-01-01']*3+['2025-12-01']),
            OUTCOME:pd.to_datetime(['2025-01-01','2025-02-01',None,'2026-03-01'])})
        tight=mature_labels(h,AS_OF)
        self.assertEqual(tight.default_12m.tolist(),[1,0,0])

    def test_temporal_embargo(self):
        split=time_splits(mature_labels(self.h,AS_OF))
        for prev,nex in [('Train','Calibration'),('Calibration','Test')]:
            self.assertLess(split[prev].origin_month.max()+pd.DateOffset(months=12),split[nex].origin_month.min())
        self.assertEqual(tuple(self.metrics.Model),MODELS)
        self.assertTrue(self.metrics['ROC AUC'].between(.5,1).all())
        cal=calibration_points(self.points)
        self.assertEqual(len(cal),20)

    def test_policy_monotonicity_and_aggregation(self):
        p=self.app
        a=apply_policy(p,MODELS[0],.12,.55,1.6,.10)
        b=apply_policy(p,MODELS[0],.18,.55,1.6,.10)
        self.assertTrue(a.approved.le(b.approved).all())
        self.assertEqual(totals(a)['approved'],int(a.approved.sum()))
        t=totals(b); self.assertGreater(t['stress'],t['base'])
        self.assertAlmostEqual(t['stress'],by_segment(b).stress_el.sum(),places=5)

    def test_stress_does_not_reselect_book(self):
        normal=apply_policy(self.app,MODELS[0],.18,.55)
        stressed=apply_policy(self.app,MODELS[0],.18,.55,2.,.10)
        self.assertTrue(normal.approved.equals(stressed.approved))
        self.assertTrue(np.allclose(normal.el_stress,normal.el_base))
        self.assertTrue(stressed.el_stress.ge(normal.el_stress).all())

    def test_segment_cap(self):
        a=apply_policy(self.app,MODELS[0],.18,.55,1.6,.1)
        t=apply_policy(self.app,MODELS[0],.18,.55,1.6,.1,'High debt burden',.10)
        excluded=a.approved & ~t.approved
        self.assertGreater(excluded.sum(),0)
        self.assertTrue(t.segment[excluded].eq('High debt burden').all())
        self.assertEqual(totals(apply_policy(self.app,MODELS[0],0,.55))['approved'],0)
        with self.assertRaises(ValueError):apply_policy(self.app,MODELS[0],.18,.55,targeted_segment='x',targeted_threshold=.2)

    def test_input_rejections(self):
        with self.assertRaises(ValueError):validate(self.a.drop(columns=['monthly_income_cop']),self.p)
        bad=self.a.copy();bad.loc[0,'account_id']=bad.loc[1,'account_id']
        with self.assertRaises(ValueError):validate(bad,self.p)
        badh=self.h.copy();badh.loc[0,OUTCOME]=pd.Timestamp('2018-01-01')
        with self.assertRaises(ValueError):validate(badh,self.p,True)
        with self.assertRaises(ValueError):score(self.p,self.h,self.a.assign(origin_month=AS_OF),AS_OF)

    def test_card_input_and_model(self):
        p,h,a=alternate('card')
        out,*_=score(p,h,a,AS_OF)
        self.assertTrue(np.allclose(out.ead_cop,(a.drawn_cop+a.limit_cop)/2))
        with self.assertRaises(ValueError):validate(a.assign(drawn_cop=a.limit_cop+1),p)
        self.assertTrue(out[MODELS[0]].between(0,1).all())

    def test_sme_input_and_model(self):
        p,h,a=alternate('sme')
        out,*_=score(p,h,a,AS_OF)
        self.assertTrue(np.allclose(out.ead_cop,a.principal_cop))
        self.assertTrue(out[MODELS[1]].between(0,1).all())

if __name__=='__main__':unittest.main()
