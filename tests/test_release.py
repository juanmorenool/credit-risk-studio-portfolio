"""Release checks for independent synthetic datasets and reproducibility."""
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest

import numpy as np

from creditstudio.comparison import Policy, compare, incremental
from creditstudio.data import AS_OF, historical_summary
from creditstudio.model import MODELS, score
from creditstudio.policy import apply_policy
from scripts.check_evidence import check_evidence, check_value
from synthetic_cases import CASES, csv_roundtrip, frames

ROOT = Path(__file__).resolve().parents[1]


class SyntheticCSVTests(unittest.TestCase):
    def test_new_synthetic_datasets_across_all_three_products(self):
        history_rates = set()
        for case in CASES:
            with self.subTest(product=case.product, seed=case.seed):
                p, history, applicants = frames(case)
                h, a = csv_roundtrip(history), csv_roundtrip(applicants)
                scored, metrics, _, windows = score(p, h, a, AS_OF)
                self.assertEqual(len(scored), case.applications)
                self.assertTrue(scored[list(MODELS)].apply(lambda col: col.between(0, 1).all()).all())
                self.assertEqual(metrics.Model.tolist(), list(MODELS))
                self.assertEqual(windows.Window.tolist(), ['Train', 'Calibration', 'Test'])
                history_rates.add(round(historical_summary(history, AS_OF)['observed_rate'], 6))
                exposure = a.drawn_cop + p.ccf*(a.limit_cop-a.drawn_cop) if p.key == 'card' else a.principal_cop
                np.testing.assert_allclose(scored.ead_cop, exposure)
                for model in MODELS:
                    with self.subTest(model=model):
                        baseline = apply_policy(scored, model, .25, p.lgd)
                        adverse = apply_policy(scored, model, .25, p.lgd, 2., .10)
                        self.assertTrue(baseline.approved.equals(adverse.approved))
                        self.assertTrue(adverse.el_stress.ge(baseline.el_stress).all())
                        args = scored, model, p.lgd, 1.6, .10, Policy(.14), Policy(.25, 'High debt burden', .12)
                        configs, segments, bridge = compare(*args)
                        self.assertEqual(configs.applications.tolist(), [case.applications]*2)
                        delta = float(configs.stress_loss_cop.iloc[1] - configs.stress_loss_cop.iloc[0])
                        self.assertIsNotNone(bridge)
                        self.assertAlmostEqual(bridge['symmetric_exposure_cop']+bridge['symmetric_loss_rate_cop'], delta, delta=.01)
                        grouped = segments.groupby('policy').stress_el.sum()
                        np.testing.assert_allclose(grouped.values, configs.stress_loss_cop.values)
                        added, _ = incremental(*args)
                        self.assertEqual(int(added.applications.iloc[0]-added.applications.iloc[1]), int(configs.approvals.iloc[1]-configs.approvals.iloc[0]))
        self.assertEqual(len(history_rates), len(CASES))

    def test_invalid_new_data_are_rejected(self):
        for case in CASES:
            with self.subTest(product=case.product):
                p, h, a = frames(case)
                with self.assertRaisesRegex(ValueError, 'missing columns'):
                    score(p, h, a.drop(columns=[p.exposure_columns[0]]), AS_OF)
                with self.assertRaisesRegex(ValueError, 'must not overlap'):
                    score(p, h, a.assign(account_id=h.account_id.iloc[:len(a)].values), AS_OF)
                with self.assertRaisesRegex(ValueError, 'must be after'):
                    score(p, h, a.assign(origin_month=AS_OF), AS_OF)

    def test_canonical_templates_only_have_the_input_headers(self):
        import csv
        for case in CASES:
            p, *_ = frames(case)
            for typ in ('history', 'applications'):
                with self.subTest(product=p.key, template=typ):
                    with (ROOT/'templates'/f'{p.key}_{typ}.csv').open(newline='', encoding='utf-8') as f:
                        rows = list(csv.reader(f))
                    self.assertEqual(len(rows), 1)
                    expected = set(p.columns) | ({'first_90dpd_month'} if typ == 'history' else set())
                    self.assertEqual(len(rows[0]), len(expected))
                    self.assertEqual(set(rows[0]), expected)


class EvidenceGuardTests(unittest.TestCase):
    def test_minor_roundoff_allowed_but_counts_and_material_changes_fail(self):
        check_value({'share': Decimal('.10000000')}, {'share': Decimal('.10000001')}, 'preview')
        with self.assertRaisesRegex(ValueError, 'approvals'):
            check_value({'approvals': 408}, {'approvals': 407}, 'preview')
        with self.assertRaisesRegex(ValueError, 'stress_loss_cop'):
            check_value({'stress_loss_cop': Decimal('2.001')}, {'stress_loss_cop': Decimal('3.1')}, 'preview')

    def test_checks_csv_schema_blanks_counts_and_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            expected, actual = Path(tmp)/'expected', Path(tmp)/'actual'
            expected.mkdir()
            actual.mkdir()
            ref = expected/'summary.csv'
            ref.write_text('segment,approved,rate\nA,7,0.700000\nB,0,\n', encoding='utf-8')
            file = actual/ref.name
            file.write_bytes(b'segment,approved,rate\r\nA,7,0.700001\r\nB,0,\r\n')
            self.assertEqual(check_evidence(expected, actual), 1)
            for bad in ('segment,accepted,rate\nA,7,0.700000\nB,0,\n',
                        'segment,approved,rate\nA,8,0.700000\nB,0,\n',
                        'segment,approved,rate\nA,7,0.700000\nB,0,0.0\n'):
                file.write_text(bad, encoding='utf-8')
                with self.assertRaises(ValueError):
                    check_evidence(expected, actual)
            file.unlink()
            with self.assertRaisesRegex(ValueError, 'file set changed'):
                check_evidence(expected, actual)
