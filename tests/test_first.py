import unittest

from scripts.first_rank import ambiguity, Ranker, MODES


class First(unittest.TestCase):
    def test_incompatible(self):
        rows = [dict(query="q", answers=list(x)) for x in ["ab", "bc", "ac", "d"]]
        s = ambiguity(rows, {"q": ["d", "e", "f"]})
        self.assertEqual((s["incompatible"], s["ceiling1"], s["ceiling3"], s["within_three"]),
                         (1, 2, 4, 1))

    def test_shared_answer(self):
        rows = [dict(query="q", answers=list(x)) for x in ["ab", "bc"]]
        self.assertEqual(ambiguity(rows)["incompatible"], 0)

    def test_permutation(self):
        rows = [dict(query="труба 159*6", answers=["а"], origins=[y]) for y in (2022, 2023)]
        ranker = Ranker(rows)
        keys = ["а", "б", "в"]
        result = ranker.order("труба 159*6", keys, {"б": {0: 1, 1: 1}}, MODES)
        self.assertEqual(result["shared"][0], "б")
        for order in result.values():
            self.assertCountEqual(order, keys)
        self.assertEqual(ranker.order("q", keys, {}, MODES)["context"], keys)
