import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.evaluate import measure
from src.preprocess import ART, config, load_rows
from src.train import fit

if __name__ == "__main__":
    cfg = config()
    train, val = load_rows("train"), load_rows("validation")
    if {r["query"] for r in train} & {r["query"] for r in val}:
        raise ValueError("Пересечение train и validation")
    model = fit(train, cfg)
    results = {}
    for mode in ("baseline", "size", "spec", "support"):
        metrics = measure(val, model, dict(cfg, ranking=mode))
        results[mode] = metrics
        print(mode, metrics["hits3"], metrics["hits1"], metrics["mean_seconds"])
    (ART / "ranking_validation.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
