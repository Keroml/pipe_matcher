import argparse
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.preprocess import ART, DATA, ROOT, config, load_rows, normalize
from src.train import fit
from src.predict import predict
from src.templates import Templates, combine

PLAN = ART / "template_validation.json"
REPORT = ART / "template_test.json"
MODES = ["support", "templates", "fallback", "mixed"]


def fingerprint() -> str:
    digest = hashlib.sha256()
    for path in [Path(__file__), *sorted((ROOT / "src").glob("*.py")), ROOT / "config.yaml",
                 DATA / "train.json", DATA / "validation.json"]:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def evaluate(rows: list, model: dict, templates: Templates, cfg: dict, modes: list) -> dict:
    catalog = {i["key"] for group in model["catalog"] for i in group}
    stats = {mode: dict(hits1=0, hits3=0, unseen_hits3=0, new_hits3=0, lost_hits3=0,
                        incomplete=0, outside_catalog=0) for mode in modes}
    elapsed = []
    absent = 0
    cache = {}
    for row in rows:
        q = normalize(row["text"])
        if q not in cache:
            start = perf_counter()
            base = [normalize(p["candidate"]) for p in predict(q, model, cfg)]
            generated = templates.generate(q)
            cache[q] = {mode: combine(base, generated, mode) for mode in modes}
            elapsed.append(perf_counter() - start)
        gold = set(map(normalize, row["answers"]))
        unseen = gold.isdisjoint(catalog)
        absent += unseen
        old = not gold.isdisjoint(cache[q]["support"])
        for mode, keys in cache[q].items():
            hit = not gold.isdisjoint(keys)
            s = stats[mode]
            s["hits1"] += bool(keys and keys[0] in gold)
            s["hits3"] += hit
            s["unseen_hits3"] += unseen and hit
            s["new_hits3"] += hit and not old
            s["lost_hits3"] += old and not hit
            s["incomplete"] += len(keys) < 3
            s["outside_catalog"] += len(set(keys) - catalog)
    for s in stats.values():
        s["Accuracy@3"] = s["hits3"] / len(rows)
        s["Exact Match@1"] = s["hits1"] / len(rows)
    return dict(rows=len(rows), queries=len(cache), unseen=absent, results=stats,
                mean_seconds=sum(elapsed)/len(elapsed), max_seconds=max(elapsed))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["validation", "test"])
    stage = parser.parse_args().stage
    cfg = config()
    if cfg["ranking"] != "support":
        raise ValueError("Для сравнения требуется ranking: support")
    train, val = load_rows("train"), load_rows("validation")
    inputs = {normalize(r["text"]) for r in train}
    valid = {normalize(r["text"]) for r in val}
    if inputs & valid or any(r["query"] != normalize(r["text"]) for r in train):
        raise ValueError("Проверьте train и validation")
    model = fit(train, cfg)
    templates = Templates(model)
    signature = fingerprint()
    if stage == "validation":
        out = evaluate(val, model, templates, cfg, MODES)
        scores = out["results"]
        selected = max(MODES[1:], key=lambda m: (scores[m]["hits3"], scores[m]["hits1"],
                                                 -scores[m]["incomplete"]))
        target = PLAN
    else:
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        if signature != plan["signature"]:
            raise ValueError("Изменились код, параметры или обучающие данные")
        selected = plan["selected"]
        test = load_rows("test")
        if (inputs | valid) & {normalize(r["text"]) for r in test}:
            raise ValueError("Пересечение с test")
        out = evaluate(test, model, templates, cfg, ["support", selected])
        target = REPORT
    out.update(selected=selected, signature=signature, training_queries=len(model["queries"]),
               template_sources=len(templates.examples))
    content = json.dumps(out, indent=2)
    target.write_text(content, encoding="utf-8")
    print(content)


if __name__ == "__main__":
    main()
