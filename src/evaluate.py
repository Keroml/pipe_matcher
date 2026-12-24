import json
from statistics import mean
from time import perf_counter

from src.predict import predict
from src.preprocess import ART, config, load_rows, normalize
from src.train import load_model


def measure(rows: list[dict], model: dict, cfg: dict) -> dict:
    known = {item["key"] for group in model["catalog"] for item in group}
    times = []
    top1 = top3 = covered = fallback = 0
    for row in rows:
        gold = set(map(normalize, row["answers"]))
        start = perf_counter()
        predictions = predict(row["text"], model, cfg)
        times.append(perf_counter() - start)
        keys = [normalize(p["candidate"]) for p in predictions]
        covered += bool(gold.intersection(known))
        top1 += bool(keys and keys[0] in gold)
        top3 += bool(gold.intersection(keys))
        fallback += any(p["notes"].startswith("Добор") for p in predictions)
    n = len(rows)
    return {"rows": n, "Accuracy@3": top3/n, "Exact Match@1": top1/n,
            "hits3": top3, "hits1": top1, "catalog_coverage": covered/n,
            "rows_with_fallback": fallback, "mean_seconds": mean(times), "max_seconds": max(times)}


def evaluate() -> None:
    model, cfg = load_model(), config()
    data = {part: load_rows(part) for part in ("train", "validation", "test")}
    seen = set()
    for part, rows in data.items():
        queries = {r["query"] for r in rows}
        if not rows or len(queries) != len(rows) or seen & queries:
            raise ValueError(f"{part}: пустая выборка или пересечение заявок")
        seen.update(queries)
    pairs = {(q, item["key"]) for q, group in zip(model["queries"], model["catalog"])
             for item in group}
    if pairs != {(r["query"], normalize(a)) for r in data["train"] for a in r["answers"]}:
        raise ValueError("Индекс устарел. Повторите обучение")
    report = {part: measure(data[part], model, cfg) for part in ("validation", "test")}
    output = json.dumps(report, indent=2)
    (ART / "evaluation_report.json").write_text(output, encoding="utf-8")
    print(output)
