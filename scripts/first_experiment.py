import argparse
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sklearn.model_selection import GroupKFold
from src.preprocess import ART, DATA, ROOT, config, load_rows, normalize
from src.train import fit
from src.predict import predict
from src.templates import Templates
from technical import Technical
from first_rank import Ranker, ambiguity, compare_years, provenance, pair, MODES

PLAN = ART / "first_validation.json"


def evaluate(train: list, rows: list, cfg: dict, modes: list) -> dict:
    model = fit(train, cfg)
    engine = Technical(train, Templates(model))
    ranker = Ranker(train)
    cache, triples, times = {}, {}, []
    results = {m: dict(hits1=0, hits3=0, gained=0, lost=0, changed=0) for m in modes}
    for q in sorted({normalize(r["text"]) for r in rows}):
        start = perf_counter()
        keys = engine.variants(q, predict(q, model, cfg))["anchored"]
        triples[q] = keys
        cache[q] = ranker.order(q, keys, engine.votes(q), modes)
        times.append(perf_counter()-start)
    for row in rows:
        q, gold = pair(row)
        keys = triples[q]
        old = keys[0] in gold
        for mode, order in cache[q].items():
            if sorted(order) != sorted(keys):
                raise ValueError("Изменился состав тройки")
            s = results[mode]
            hit = order[0] in gold
            s["hits1"] += hit
            s["hits3"] += not gold.isdisjoint(order)
            s["changed"] += keys[0] != order[0]
            s["gained"] += hit and not old
            s["lost"] += old and not hit
    for s in results.values():
        s["Exact Match@1"] = s["hits1"]/len(rows)
        s["Accuracy@3"] = s["hits3"]/len(rows)
    return dict(results=results, ambiguity=ambiguity(rows, triples),
                mean_seconds=sum(times)/len(times), max_seconds=max(times))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["validation", "test"])
    stage = parser.parse_args().stage
    cfg = config()
    train, val = load_rows("train"), load_rows("validation")
    inputs = {normalize(r["text"]) for r in train}
    valid = {normalize(r["text"]) for r in val}
    if inputs & valid or any(r["query"] != normalize(r["text"]) for r in train+val):
        raise ValueError("Проверьте выборки")
    h = hashlib.sha256()
    for path in [Path(__file__), ROOT/"scripts/first_rank.py", ROOT/"scripts/technical.py",
                 *sorted((ROOT/"src").glob("*.py")), ROOT/"config.yaml",
                 DATA/"train.json", DATA/"validation.json"]:
        h.update(path.read_bytes())
    if stage == "validation":
        train = provenance(train, cfg)
        origins = [r["origins"] for r in train]
        h.update(json.dumps(origins).encode())
        out = evaluate(train, val, cfg, MODES)
        folds = []
        for a,b in GroupKFold(5).split(train, groups=[r["query"] for r in train]):
            folds.append(evaluate([train[i] for i in a], [train[i] for i in b], cfg, MODES)["results"])
        totals = {m: sum(f[m]["hits1"] for f in folds) for m in MODES}
        def score(m: str) -> float:
            return (totals[m]/len(train) + out["results"][m]["Exact Match@1"])/2
        selected = max(MODES[1:], key=score)
        out.update(train=ambiguity(train), years=compare_years(train), folds=folds,
                   totals=totals, origins=origins, recommendation=max(MODES, key=score))
        target = PLAN
        print(out["train"], out["years"], totals, out["recommendation"])
    else:
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        origins = plan["origins"]
        h.update(json.dumps(origins).encode())
        if h.hexdigest() != plan["signature"]:
            raise ValueError("Изменились условия эксперимента")
        selected = plan["selected"]
        train = [dict(r, origins=y) for r,y in zip(train, origins, strict=True)]
        test = load_rows("test")
        if (inputs | valid) & {normalize(r["text"]) for r in test} or any(
                r["query"] != normalize(r["text"]) for r in test):
            raise ValueError("Пересечение или ошибка нормализации")
        out = evaluate(train, test, cfg, ["anchored", selected])
        target = ART / "first_test.json"
    out.update(selected=selected, signature=h.hexdigest())
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(selected, out["ambiguity"], out["results"], out["mean_seconds"])


if __name__ == "__main__":
    main()
