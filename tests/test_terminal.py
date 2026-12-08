"""Terminal layout: prove the new presentation tracks the existing engine."""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from creditstudio.views.components import esc

APP = Path(__file__).resolve().parents[1] / 'app.py'


class TestTerminal(unittest.TestCase):
    def test_policy_strip_tracks_results_and_handles_empty_book(self):
        a = AppTest.from_file(str(APP), default_timeout=30).run()
        a.radio(key='view').set_value('Policy comparison').run()

        def strip():
            return next(markdown.value for markdown in a.markdown
                        if 'class="studio-strip"' in markdown.value)

        self.assertIn('+408', strip())
        self.assertIn('14.0%', strip())
        self.assertIn('COP 619.1m', strip())
        a.slider(key='compare_view-b-general-maximum-base-pd').set_value(0).run()
        self.assertFalse(a.exception)
        self.assertIn('-973', strip())
        self.assertIn('—', strip())
        self.assertFalse(any('class="studio-stack"' in m.value for m in a.markdown))

    def test_html_escape_prevents_user_data_from_becoming_markup(self):
        self.assertEqual(esc('<script data-k="a">&</script>'),
                         '&lt;script data-k=&quot;a&quot;&gt;&amp;&lt;/script&gt;')
