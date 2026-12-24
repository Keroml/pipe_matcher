import unittest

from src.templates import Templates, combine, extract, render


class TemplateTest(unittest.TestCase):
    def test_roundtrip(self):
        q = "труба группа 2 159*6 к52"
        a = "труба и2-159*6-к52 ту 123 труба 159*6-к52-2 ту 456"
        pattern = extract(q, a)
        self.assertEqual(render(pattern, ("114*7.5", "4", "50")),
                         "труба и4-114*7.5-к50 ту 123 труба 114*7.5-к50-4 ту 456")
        self.assertIsNone(extract(q, "труба и2-159*7-к52"))
        self.assertIsNone(extract(q, "труба и2-159*6-к50"))

    def test_independent_sources(self):
        model = dict(queries=["труба 159*6"], catalog=[[dict(key="труба 159*6 ту 123")]])
        self.assertEqual(Templates(model).generate("труба 114*6"), [])
        model["queries"].append("труба 168*8")
        model["catalog"].append([dict(key="труба 168*8 ту 123")])
        self.assertEqual(Templates(model).generate("труба 114х6"), ["труба 114*6 ту 123"])
        self.assertEqual(Templates(model).generate("труба 820х6"), [])

    def test_merge(self):
        self.assertEqual(combine(["a","b","c"], ["a","d"], "mixed"), ["a","d","b"])
