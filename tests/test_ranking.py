import unittest

from src.attributes import attributes
from src.predict import predict
from src.train import fit


class Ranking(unittest.TestCase):
    def test_features(self) -> None:
        self.assertEqual(attributes("труба и2-159*6.5-к52 ту"), ((159, 6.5), "2", "52"))
        self.assertEqual(attributes("группа 4 114*7 к50"), ((114, 7), "4", "50"))

    def test_support(self) -> None:
        cfg = dict(ngram_range=[2, 4], ranking="support", seamless_boost=0)
        q = "труба группа 2 159*6 к52"
        options = ["А 159х6", "Б 159х6", "В 159х8", "Г 219х6"]
        rows = [dict(query=q, year=2022, sheet="НГП", answers=options),
                dict(query=q+" ту", year=2023, sheet="НГП", answers=["Б 159х6"])]
        model = fit(rows, cfg)
        out = predict(q, model, cfg)
        self.assertEqual([x["candidate"] for x in out], [options[1], options[0], options[2]])
        self.assertAlmostEqual(out[0]["confidence"], 1)
        self.assertEqual(out, predict(q, fit(rows[::-1], cfg), cfg))
        self.assertEqual(predict(q, model, dict(cfg, ranking="baseline"))[0]["candidate"], options[0])
