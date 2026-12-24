import re

from src.preprocess import normalize


def diameter(text: str) -> float | None:
    match = re.search(r"(\d+(?:\.\d+)?)\*\d+(?:\.\d+)?", normalize(text))
    return float(match[1]) if match else None


def rerank(query: str, hits: list[tuple[float, dict, float]], boost: float) -> list[dict]:
    size = diameter(query)
    promote = size is not None and size < 530 and "электросварн" in query
    kept = []
    for score, item, delta in hits:
        other = item["diameter"]
        mismatch = size is not None and other is not None and size != other
        bonus = boost if promote and "бесшовн" in item["key"] and not mismatch else 0
        note = ""
        if mismatch:
            continue
        elif size is not None and other is None:
            note = "Диаметр не распознан"
        if bonus:
            note = (note + f" Повышение ранга +{bonus:g}").strip()
        row = dict(candidate=item["candidate"], confidence=score,
                   source_year=item["year"], source_sheet=item["sheet"], notes=note)
        kept.append((-(score + bonus + delta), -score, item["key"], row))
    chosen = sorted(kept)[:3]
    return [dict(rank=i, **entry[-1]) for i, entry in enumerate(chosen, 1)]

