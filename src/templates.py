"""Эксперимент. Сгенерированные строки не являются позициями справочника."""
import re
from collections import defaultdict
from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

from src.attributes import attributes
from src.preprocess import normalize

SIZE = re.compile(r"\d+(?:\.\d+)?\*\d+(?:\.\d+)?")
CLASS = re.compile(r"(?<![а-яa-z])[кk]\s*(\d{2})\b")
GROUP = re.compile(r"(\bи|(?<=\{k\})-)(\d+)\b")


@lru_cache(maxsize=4096)
def fields(q: str) -> tuple:
    dims, group, strength = attributes(q)
    sizes = set(SIZE.findall(q))
    family = next((x for x in ("обсадн", "нкт", "насосно-компрессор") if x in q), "общая")
    if len(sizes) != 1 or not dims:
        return None, None, None
    masked = SIZE.sub("размер", q)
    masked = CLASS.sub("класс", masked)
    masked = re.sub(r"\bгруппа\s*\d+", "группа", masked)
    return (family, dims[0] >= 530, bool(group), bool(strength)), masked, (sizes.pop(), group, strength)


def extract(q: str, answer: str) -> str | None:
    _, _, values = fields(q)
    if not values or "{" in answer or "цен" in answer or len(answer) > 500:
        return None
    size, group, strength = values
    if set(SIZE.findall(answer)) != {size}:
        return None
    pattern = SIZE.sub("{s}", answer)
    if strength:
        if any(k != strength for k in CLASS.findall(pattern)):
            return None
        pattern = CLASS.sub("к{k}", pattern)
    if group:
        if any(g != group for _, g in GROUP.findall(pattern)):
            return None
        pattern = GROUP.sub(r"\1{g}", pattern)
    # Допускаются только обратимые подстановки.
    return pattern if render(pattern, values) == answer else None


def render(pattern: str, values: tuple) -> str:
    size, group, strength = values
    return pattern.replace("{s}", size).replace("{g}", group or "").replace("{k}", strength or "")


class Templates:
    def __init__(self, model: dict):
        self.examples = []
        for q, items in zip(model["queries"], model["catalog"]):
            patterns = {p for item in items if (p := extract(q, item["key"]))}
            if patterns:
                self.examples.append((fields(q), sorted(patterns)))
        if not self.examples:
            raise ValueError("Нет обратимых шаблонов на train")
        self.vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 4))
        matrix = self.vectorizer.fit_transform([f[1] for f, _ in self.examples])
        self.index = NearestNeighbors(metric="cosine", algorithm="brute").fit(matrix)

    def generate(self, query: str) -> list[str]:
        bucket, masked, values = fields(normalize(query))
        if not values:
            return []
        distances, indices = self.index.kneighbors(self.vectorizer.transform([masked]),
                                                   n_neighbors=len(self.examples))
        votes = defaultdict(list)
        for d, idx in zip(distances[0], indices[0]):
            (other, _, _), patterns = self.examples[idx]
            if other != bucket or d > 0.65:
                continue
            for key in {render(p, values) for p in patterns}:
                votes[key].append(float(1 - d))
        # Один голос на уникальную заявку. Близкие описания имеют больший вес.
        scores = {k: sum(x**6 for x in sorted(v, reverse=True)[:10])
                  for k, v in votes.items() if len(v) >= 2}
        return sorted(scores, key=lambda k: (-scores[k], k))[:3]


def combine(base: list[str], generated: list[str], mode: str) -> list[str]:
    if mode == "support":
        return base
    if mode == "templates":
        return generated
    if mode == "mixed":
        order = generated[:1] + base[:1] + generated[1:] + base[1:]
    elif mode == "fallback":
        order = generated + base
    else:
        raise ValueError(mode)
    return list(dict.fromkeys(order))[:3]
