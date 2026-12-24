"""Отдельное исследование. Все признаки вычисляются из текста заявки."""
import re
from collections import defaultdict
from functools import lru_cache

from src.attributes import attributes
from src.preprocess import normalize
from src.templates import Templates, fields, extract, render, combine


@lru_cache(maxsize=4096)
def specs(text: str) -> frozenset[str]:
    q = normalize(text)
    tokens = set()
    for name, regex in (
        ("тип", r"бесшовн|электросварн|обсадн|нкт|оттг|оттм"),
        ("стандарт", r"\b(?:гост|ттт|ту)\s*(?:р\s*)?\d+(?:[.-][а-я\d]+)*"),
        ("слой", r"внутренн\w*(?=.{0,30}покрыт)|наружн\w*(?=.{0,30}покрыт)"),
        ("изоляция", r"трехслойн|трёхслойн|усиленн|ппу|эпоксидн"),
        ("конструкция", r"конструкц\w*\s*№?\s*(\d+)"),
        ("вязкость", r"k[cс][uv](?:\s*(?:=|не менее)?\s*\d+(?:\.\d+)?)?"),
        ("температура", r"[tт]\s*=?\s*(-\d+)"),
    ):
        for value in re.findall(regex, q):
            if name == "слой":
                value = value[:5]
            tokens.add(name + ":" + re.sub(r"\s+", "", value).replace("ё", "е"))
    for m in re.finditer(r"(?<!\w)\d{2}[гхс][а-я0-9]{1,6}\b", q):
        excluded = re.search(r"исключая[^.;]{0,80}$", q[:m.start()])
        tokens.add(("исключено:" if excluded else "сталь:") + m[0])
    return frozenset(tokens)


def top_three(weights: dict, diverse: bool, first: str = "") -> list[str]:
    # Каждая пара (заявка, набор допустимых ответов) учитывается отдельно.
    chosen, covered = [], set()
    if first:
        chosen.append(first)
        covered.update(weights.get(first, {}))
    for _ in range(3 - len(chosen)):
        def priority(key: str) -> tuple:
            votes = weights[key]
            gain = sum(v for i, v in votes.items() if not diverse or i not in covered)
            return -gain, -sum(votes.values()), key
        remaining = weights.keys() - set(chosen)
        if not remaining:
            break
        best = min(remaining, key=priority)
        chosen.append(best)
        covered.update(weights[best])
    return chosen


class Technical:
    def __init__(self, train: list, old: Templates):
        self.old = old
        groups = defaultdict(list)
        for i, row in enumerate(train):
            q = row["query"]
            patterns = {p for a in row["answers"] if (p := extract(q, normalize(a)))}
            if patterns:
                groups[q].append((i, sorted(patterns)))
        self.sources = [(q, groups[q]) for q in sorted(groups)]
        if [fields(q) for q, _ in self.sources] != [f for f, _ in old.examples]:
            raise ValueError("Исходные шаблоны и индекс расходятся")

    def votes(self, q: str) -> dict:
        bucket, masked, values = fields(q)
        if not values:
            return {}
        vector = self.old.vectorizer.transform([masked])
        ds, ids = self.old.index.kneighbors(vector, n_neighbors=len(self.sources))
        weights, witnesses = defaultdict(dict), defaultdict(set)
        a = specs(q)
        for d, idx in zip(ds[0], ids[0]):
            source, rows = self.sources[idx]
            if fields(source)[0] != bucket or d > 0.65:
                continue
            b = specs(source)
            overlap = len(a & b) / max(1, len(a | b))
            sim = 0.7 * (1 - float(d)) + 0.3 * overlap
            for i, patterns in rows:
                for pattern in patterns:
                    key = render(pattern, values)
                    weights[key][i] = sim**6
                    witnesses[key].add(source)
        return {k: v for k, v in weights.items() if len(witnesses[k]) >= 2}

    def variants(self, q: str, predictions: list) -> dict:
        base = [normalize(p["candidate"]) for p in predictions]
        old = self.old.generate(q)
        votes = self.votes(q)
        plain = top_three(votes, False)
        diverse = top_three(votes, True)
        # При согласии каталога и шаблонов повышаем подтверждённый ответ.
        agreed = [k for k in diverse if k in base]
        exact = [k for k, p in zip(base, predictions)
                 if attributes(q)[0] and attributes(k) == attributes(q)
                 and p["confidence"] >= 0.8]
        def fill(keys: list) -> list:
            return combine(base, keys, "fallback")
        leader = fill(old)[0]
        anchored = top_three(votes, True, leader)
        return {"anchored": fill(anchored), "support": base, "fallback": fill(old), "technical": fill(plain),
                "diverse": fill(diverse), "agreement": fill(agreed + diverse),
                "gate": fill(exact[:1] + agreed + diverse),
                "conservative": fill([k for k in old if k in base] + old[:1] + diverse + old)}
