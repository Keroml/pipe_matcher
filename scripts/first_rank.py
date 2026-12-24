"""Статистика и перестановка фиксированной тройки. Год запроса не используется."""
from collections import Counter, defaultdict
from itertools import combinations

import pandas as pd

from src.preprocess import ROOT, answers, input_name, normalize
from src.templates import extract
from src.attributes import attributes


def pair(row: dict) -> tuple:
    return row["query"], frozenset(map(normalize, row["answers"]))


def provenance(train: list, cfg: dict) -> list:
    allowed = dict.fromkeys(map(pair, train))
    years = defaultdict(set)
    target = cfg["target_column"]
    for year, path in cfg["files"].items():
        with pd.ExcelFile(ROOT / path, engine="openpyxl") as book:
            for sheet in cfg["sheets"]:
                df = book.parse(sheet, keep_default_na=False)
                df.columns = [str(x).strip() for x in df.columns]
                col = input_name(df, target, cfg.get("input_column"))
                queries = df[col].astype(str).map(normalize)
                for i in queries[queries.isin({k[0] for k in allowed})].index:
                    key = queries[i], frozenset(map(normalize, answers(str(df.at[i, target]))))
                    if key in allowed:
                        years[key].add(int(year))
    if set(years) != set(allowed):
        raise ValueError("Книги расходятся с train")
    return [dict(r, origins=sorted(years[pair(r)])) for r in train]


def ambiguity(rows: list, triples: dict | None = None) -> dict:
    groups = defaultdict(list)
    for row in rows:
        q, gold = pair(row)
        groups[q].append(gold)
    out = dict(rows=len(rows), queries=len(groups), repeated=0, incompatible=0,
               ceiling1=0, ceiling3=0, within_three=0)
    for q, sets in groups.items():
        counts = Counter(k for g in sets for k in g)
        out["repeated"] += len(sets) > 1
        out["incompatible"] += max(counts.values()) < len(sets)
        out["ceiling1"] += max(counts.values())
        out["ceiling3"] += max(sum(not s.isdisjoint(c) for s in sets)
                               for c in combinations(counts, min(3, len(counts))))
        if triples is not None:
            out["within_three"] += max((counts[k] for k in triples[q]), default=0)
    if triples is None:
        del out["within_three"]
    return out


def compare_years(train: list) -> dict:
    pools = {2022: defaultdict(set), 2023: defaultdict(set)}
    stats, counts = {}, {}
    for year, mapping in pools.items():
        rows = [r for r in train if year in r["origins"]]
        freq = Counter()
        for row in rows:
            q, gold = pair(row)
            mapping[q].update(gold)
            freq.update({p for a in gold if (p := extract(q, a))})
        counts[year] = set(freq)
        stats[year] = dict(ambiguity(rows), patterns=len(freq), top=freq.most_common(5))
    a, b = pools.values()
    common = a.keys() & b.keys()
    return dict(by_year=stats, common_queries=len(common),
                disjoint_answers=sum(a[q].isdisjoint(b[q]) for q in common),
                same_answers=sum(a[q] == b[q] for q in common),
                both_years=sum(len(r["origins"]) == 2 for r in train),
                common_patterns=len(counts[2022] & counts[2023]))


MODES = ["anchored", "frequency", "balanced", "shared", "specific", "context", "consensus", "strict"]


class Ranker:
    def __init__(self, rows: list):
        self.rows = rows
        self.freq = Counter()
        for row in rows:
            q, gold = pair(row)
            self.freq.update({p for a in gold if (p := extract(q, a))})
        self.mass = Counter(y for r in rows for y in r["origins"])
        self.new = frozenset(i for i, r in enumerate(rows) if 2023 in r["origins"])

    def order(self, q: str, keys: list, votes: dict, modes: list) -> dict:
        if not votes:
            return {m: keys for m in modes}
        _, group, strength = attributes(q)
        # Оценка доли источников 2023 по аналогичным заявкам train.
        nearby = {i: w for pool in votes.values() for i, w in pool.items()}
        mix = sum(w * (i in self.new) / len(self.rows[i]["origins"])
                  for i, w in nearby.items()) / sum(nearby.values())
        scores = {}
        for key in keys:
            support = votes.get(key, {})
            yearly = Counter()
            specific = 0.0
            for i, weight in support.items():
                row = self.rows[i]
                _, g, k = attributes(row["query"])
                specific += weight * (1 + bool(group and group == g) + bool(strength and strength == k))
                for y in row["origins"]:
                    yearly[y] += weight / len(row["origins"])
            a, b = (yearly[y] / max(1, self.mass[y]) for y in (2022, 2023))
            scores[key] = dict(anchored=0, frequency=self.freq[extract(q, key)],
                               balanced=a+b, shared=min(a, b), specific=specific,
                               context=(1-mix)*a + mix*b)
        orders = {m: sorted(keys, key=lambda k: -scores[k][m]) for m in MODES[:-2]}
        # Сдвиг только при независимом от года подтверждении по признакам.
        best = orders["shared"][0]
        for mode, checks in (("consensus", ["specific"]), ("strict", ["specific", "frequency"])):
            ok = scores[best]["shared"] > 0 and all(orders[m][0] == best for m in checks)
            orders[mode] = [best] + [k for k in keys if k != best] if ok else keys
        return {m: orders[m] for m in modes}
