import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest


class Interface(unittest.TestCase):
    def test_search(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),
                                default_timeout=30).run()
        app.text_input[0].set_value("Труба бесшовная 159х6 К52")
        app.button[0].click().run()
        self.assertFalse(app.exception or app.error)
        self.assertEqual(len(app.dataframe[0].value), 3)
        app.text_input[0].set_value("zzzzzzzzzz")
        app.button[0].click().run()
        self.assertTrue(any("Требуется анализ эксперта" in w.value for w in app.warning))
