import ast
from pathlib import Path
from string import Formatter
import unittest

from streamlit.testing.v1 import AppTest
from creditstudio.views.i18n import ES, LANGUAGE, translate

ROOT=Path(__file__).resolve().parents[1]

class LanguageTests(unittest.TestCase):
    def test_literal_translations_and_placeholders_are_complete(self):
        def placeholders(text):
            return sorted(field for _,field,_,_ in Formatter().parse(text) if field is not None)
        for en,es in ES.items():
            self.assertEqual(placeholders(en),placeholders(es),en)
        for path in [ROOT/'app.py',*(ROOT/'creditstudio/views').glob('*.py')]:
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in ('tr','select_enum') and node.args:
                    value=node.args[0 if node.func.id=='tr' else 1]
                    if isinstance(value,ast.Constant) and isinstance(value.value,str):
                        self.assertIn(value.value,ES,f'{path.name}:{node.lineno}')
        self.assertEqual(translate('custom user segment','es'),'custom user segment')

    def test_language_preserves_view_and_policy_state(self):
        a=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
        a.radio(key='view').set_value('Policy comparison').run()
        field='compare_view-a-maximum-base-pd'
        a.slider(key=field).set_value(16).run()
        a.select_slider(key='base-pd-uplift').set_value(1.50).run()
        a.selectbox(key='compare_view-shared-probability-model-en').set_value('Gradient boosting').run()
        en_metrics=[m.value for m in a.metric]
        a.radio(key=LANGUAGE).set_value('es').run()
        self.assertFalse(a.exception)
        self.assertEqual(a.radio(key='view').value,'Policy comparison')
        self.assertEqual(a.slider(key=field).value,16)
        self.assertEqual(a.select_slider(key='base-pd-uplift').value,1.50)
        self.assertEqual(a.selectbox(key='compare_view-shared-probability-model-es').value,'Gradient boosting')
        self.assertIn('Tasa de aprobación',[m.label for m in a.metric])
        self.assertEqual(en_metrics[0],a.metric[0].value)
        self.assertTrue(any('¿Qué cambia entre las dos políticas?'==m.value for m in a.subheader))
        a.radio(key=LANGUAGE).set_value('en').run()
        self.assertFalse(a.exception)
        self.assertEqual(en_metrics,[m.value for m in a.metric])

    def test_spanish_navigation_and_uploaded_data_controls(self):
        a=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
        a.radio(key=LANGUAGE).set_value('es').run()
        for view,label in [('Portfolio','¿Dónde se acumuló la mora?'),('Approval lab','¿Qué solicitudes aprobaríamos?'),('Model validation','¿Qué modelo justifica su uso?')]:
            a.radio(key='view').set_value(view).run()
            self.assertFalse(a.exception)
            self.assertIn(label,[m.value for m in a.subheader])
        a.radio(key='data-source').set_value('Load product data').run()
        a.selectbox(key='product-profile-es').set_value('card').run()
        self.assertFalse(a.exception)
        self.assertTrue(any('TARJETAS DE CRÉDITO' in m.value for m in a.markdown))
        a.radio(key=LANGUAGE).set_value('en').run()
        self.assertEqual(a.selectbox(key='product-profile-en').value,'card')
        self.assertEqual(a.radio(key='data-source').value,'Load product data')
