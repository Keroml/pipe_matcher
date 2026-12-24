import unittest

from scripts.technical import specs, top_three


class TechnicalTest(unittest.TestCase):
    def test_features(self):
        tokens = specs("Труба 159х6 09Г2С ГОСТ 8732-78 с наружным покрытием конструкция №1 KCV 34 при t=-40")
        self.assertTrue({"сталь:09г2с", "стандарт:гост8732-78", "конструкция:1",
                         "слой:наруж", "вязкость:kcv34", "температура:-40"} <= tokens)
        self.assertIn("исключено:09г2с", specs("исключая марку стали 09Г2С"))

    def test_coverage(self):
        weights = {"a": {0: 1}, "b": {0: 1}, "c": {1: 0.7}, "d": {2: 0.6}}
        self.assertEqual(top_three(weights, True), ["a", "c", "d"])
        self.assertEqual(top_three(weights, False), ["a", "b", "c"])
        self.assertEqual(top_three({}, True), [])
        self.assertEqual(top_three(weights, True, "b"), ["b", "c", "d"])
        self.assertEqual(top_three(weights, True, "x"), ["x", "a", "c"])
