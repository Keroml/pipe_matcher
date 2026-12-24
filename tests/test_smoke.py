import unittest

import pandas as pd

from src.heuristics import diameter
from src.predict import predict
from src.preprocess import answers, input_name, normalize, split
from src.train import fit


class Smoke(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = dict(ngram_range=[2, 4], seamless_boost=0.05, random_state=42,
                        validation_fraction=0.15, test_fraction=0.15)
        self.rows = [dict(query="электросварная 159*6", year=2022, sheet="НГП",
                          answers=["А 159x6", "Бесшовная 159х7", "В 530x8", "Г 820х8"])]

    def test_merge_queries(self):
        from src.preprocess import merge_queries
        rows = merge_queries(self.rows + [dict(self.rows[0], answers=["А 159х6", "Д 159x6"], year=2023)])
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(rows[0]["answers"]), 5)
        self.assertEqual(rows[0]["sources"]["д 159*6"]["year"], 2023)

    def test_sizes(self) -> None:
        for sign in "xх×*":
            text = f" ТРУБА   159 {sign} 6 "
            self.assertEqual(normalize(text), "труба 159*6")
            self.assertEqual(diameter(text), 159)
        self.assertEqual(normalize("114х7,4"), "114*7.4")
        self.assertIsNone(diameter("ГОСТ 8732-78"))

    def test_answers(self) -> None:
        self.assertEqual(answers("А, , или Б, "), ["А", "Б"])
        self.assertEqual(len(answers("Труба\nДополнительно: А или Б")), 1)

    def test_auto(self) -> None:
        table = pd.DataFrame({"ID": [1], "МТР": ["Труба"], "Замены": ["текст длиннее"]})
        self.assertEqual(input_name(table, "Замены", None), "МТР")

    def test_ranking(self) -> None:
        model = fit(self.rows, self.cfg)
        rows = predict("электросварная 159х6", model, self.cfg)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(0 <= r["confidence"] <= 1 for r in rows))
        self.assertTrue(rows[0]["candidate"].startswith("Бесшовная"))
        self.assertTrue(all(diameter(r["candidate"]) == 159 for r in rows))
        self.assertEqual(predict("325х6", model, self.cfg), [])
        self.assertEqual(rows, predict("электросварная 159x6", model, self.cfg))
        with self.assertRaises(ValueError):
            predict("  ", model, self.cfg)

    def test_groups(self) -> None:
        rows = [dict(query=normalize(x)) for x in ["159х6", "159x6", "б", "в", "г"]]
        groups = split(rows, self.cfg)
        self.assertEqual(sum(len({r["query"] for r in g}) for g in groups.values()), 4)
        self.assertEqual(groups, split(rows, self.cfg))
