import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")

class TestStreamlit(unittest.TestCase):
    def test_app_renders_and_controls_recompute(self):
        a=AppTest.from_file(APP,default_timeout=30).run()
        self.assertFalse(a.exception)
        self.assertEqual(a.metric[0].value,'18,900')
        a.radio(key='view').set_value('Approval lab').run()
        self.assertFalse(a.exception)
        self.assertEqual(a.metric[0].value,'64.1%')
        next(w for w in a.slider if w.label=='Maximum base PD (%)').set_value(12).run()
        self.assertFalse(a.exception)
        self.assertLess(float(a.metric[0].value[:-1]),64.1)
        next(w for w in a.selectbox if w.label=='Optional segment cap').set_value('High debt burden').run()
        self.assertFalse(a.exception)
        self.assertTrue(any('Compared with the same policy' in m.value for m in a.markdown))
        a.radio(key='view').set_value('Model validation').run()
        self.assertFalse(a.exception)
        self.assertEqual(len(a.dataframe),3)

    def test_alternate_product_templates_visible(self):
        a=AppTest.from_file(APP,default_timeout=30).run()
        next(w for w in a.radio if w.label=='Data source').set_value('Load product data').run()
        self.assertFalse(a.exception)
        for key,label in [('card','CREDIT CARDS'),('sme','SME TERM LOANS')]:
            next(w for w in a.selectbox if w.label=='Product').set_value(key).run()
            self.assertFalse(a.exception)
            self.assertTrue(any(label in m.value for m in a.markdown))
            self.assertTrue(any('Upload both CSVs' in m.value for m in a.info))

    def test_comparison_reports_undefined_rate_on_empty_book(self):
        a=AppTest.from_file(APP,default_timeout=30).run()
        a.radio(key='view').set_value('Policy comparison').run()
        self.assertFalse(a.exception)
        self.assertTrue(any('B vs A: +408 approvals' in m.value for m in a.markdown))
        next(w for w in a.slider if w.label=='A: maximum base PD (%)').set_value(0).run()
        self.assertFalse(a.exception)
        self.assertTrue(any('loss-rate bridge is undefined' in m.value for m in a.info))
