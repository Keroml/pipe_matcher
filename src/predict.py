from src.attributes import adjustment
from src.heuristics import rerank
from src.preprocess import normalize


def predict(text: str, model: dict, cfg: dict) -> list[dict]:
    query = normalize(text)
    if not query:
        raise ValueError("Введите описание трубы")
    mode = cfg.get("ranking", "baseline")
    if mode not in {"baseline", "size", "spec", "support"}:
        raise ValueError("Неизвестный режим ranking")
    vector = model["vectorizer"].transform([query])
    distances, indices = model["index"].kneighbors(vector, n_neighbors=len(model["queries"]))
    best, counts = {}, {}
    for dist, idx in zip(distances[0], indices[0]):
        score = max(0.0, min(1.0, 1.0 - float(dist)))
        source = model["queries"][idx]
        for item in model["catalog"][idx]:
            key = item["key"]
            counts[key] = counts.get(key, 0) + 1
            delta = adjustment(query, source, key, mode)
            order = (-(score + delta), -score, idx)
            if key not in best or order < best[key][0]:
                best[key] = (order, score, item, delta)
    hits = []
    for key, (_, score, item, delta) in best.items():
        if mode == "support":
            delta += 0.08 * min(counts[key] - 1, 3)
        hits.append((score, item, delta))
    return rerank(query, hits, cfg["seamless_boost"])
