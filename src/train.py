import logging
import joblib

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

from src.heuristics import diameter
from src.preprocess import ART, config, load_rows, normalize

MODEL = ART / "model.pkl"


def fit(rows: list[dict], cfg: dict) -> dict:
    groups = {}
    for row in rows:
        options = groups.setdefault(row["query"], {})
        for answer in row["answers"]:
            key = normalize(answer)
            options.setdefault(key, dict(key=key, candidate=answer, diameter=diameter(answer),
                                         **row.get("sources", {}).get(key, dict(year=row["year"], sheet=row["sheet"]))))
    queries = sorted(groups)
    vectorizer = TfidfVectorizer(analyzer="char", lowercase=True,
                                 ngram_range=tuple(cfg["ngram_range"]))
    matrix = vectorizer.fit_transform(queries)
    index = NearestNeighbors(metric="cosine", algorithm="brute", n_jobs=1).fit(matrix)
    return dict(vectorizer=vectorizer, index=index, queries=queries,
                catalog=[list(groups[q].values()) for q in queries])


def train() -> None:
    model = fit(load_rows("train"), config())
    ART.mkdir(parents=True, exist_ok=True)
    tmp = MODEL.with_suffix(".tmp")
    joblib.dump(model, tmp, protocol=5)
    tmp.replace(MODEL)
    logging.info("В индексе %d заявок. %s", len(model["queries"]), MODEL)


def load_model() -> dict:
    if not MODEL.exists():
        raise FileNotFoundError("Сначала запустите scripts/train_model.py")
    return joblib.load(MODEL)
