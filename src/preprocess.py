import json
import logging
import random
import re
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
ART = ROOT / "artifacts"


def config() -> dict:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    if not 0 <= cfg["confidence_threshold"] <= 1 or cfg["seamless_boost"] < 0:
        raise ValueError("Порог должен быть в [0,1], надбавка неотрицательна")
    return cfg


def normalize(text: str) -> str:
    text = re.sub(r"(?<=\d)\s*[хx×*]\s*(?=\d)", "*", text.lower())
    text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    text = re.sub(r'[«»";!?()\[\],]+', " ", text)
    return " ".join(text.split())


def answers(raw: str) -> list[str]:
    # В технических условиях «или» может соединять требования к испытаниям.
    header, *details = re.split(r"(?im)(?=^\s*Дополнительно\s*:)", raw, maxsplit=1)
    parts = re.split(r"\bили\b", header, flags=re.I)
    if details:
        parts[-1] += details[0]
    clean = [re.sub(r"^[,\s]+|[,\s]+$", "", part) for part in parts]
    return list(dict.fromkeys(x for x in clean if normalize(x)))


def input_name(df: pd.DataFrame, target: str, explicit: str | None) -> str:
    cols = [c for c in df if c != target]
    if explicit:
        if explicit not in cols:
            raise ValueError(f"Проверьте input_column. Доступны {cols}")
        return explicit
    for name in ("Наименование", "Заявка", "Текст", "Запрос", "Описание"):
        for col in cols:
            if col.casefold() == name.casefold():
                return col
    lengths = {}
    for col in cols:
        values = [len(v.strip()) for v in df[col] if isinstance(v, str) and v.strip()]
        if values:
            lengths[col] = sum(values) / len(values)
    if not lengths:
        raise ValueError("Нет текстовых колонок. Укажите input_column")
    return max(lengths, key=lengths.get)


def read_rows(cfg: dict) -> list[dict]:
    rows = []
    seen = set()
    target = cfg["target_column"]
    for year, path in cfg["files"].items():
        file = ROOT / path
        if not file.is_file():
            raise FileNotFoundError(f"Скопируйте книгу в {file} или измените files")
        with pd.ExcelFile(file, engine="openpyxl") as book:
            for sheet in cfg["sheets"]:
                if sheet not in book.sheet_names:
                    raise ValueError(f"{file.name}: нет листа {sheet}, есть {book.sheet_names}")
                df = book.parse(sheet, keep_default_na=False).dropna(how="all")
                df.columns = [str(c).strip() for c in df]
                if target not in df or not df.columns.is_unique:
                    raise ValueError(f"{file.name}/{sheet}: проверьте {target} и заголовки {list(df)}")
                col = input_name(df, target, cfg.get("input_column"))
                logging.info("%s / %s: %s, строк %d", year, sheet, col, len(df))
                for value, raw in zip(df[col], df[target]):
                    query = normalize(str(value))
                    options = answers(str(raw))
                    key = query, tuple(sorted(set(map(normalize, options))))
                    if not query or not options or key in seen:
                        continue
                    seen.add(key)
                    rows.append(dict(text=str(value), query=query, raw_target=str(raw),
                                     answers=options, year=int(year), sheet=sheet))
    return merge_queries(rows)


def merge_queries(rows):
    by_query = {}
    for row in rows:
        rec = by_query.setdefault(row["query"], dict(row, answers=[], sources={}))
        for answer in row["answers"]:
            key = normalize(answer)
            if key and key not in rec["sources"]:
                rec["answers"].append(answer)
                rec["sources"][key] = dict(year=row["year"], sheet=row["sheet"])
    return list(by_query.values())


def split(rows: list[dict], cfg: dict) -> dict[str, list[dict]]:
    keys = sorted({r["query"] for r in rows})
    random.Random(cfg["random_state"]).shuffle(keys)
    v, t = cfg["validation_fraction"], cfg["test_fraction"]
    a, b = max(1, round(len(keys)*v)), max(1, round(len(keys)*t))
    if min(v, t) <= 0 or v+t >= 1 or a+b >= len(keys):
        raise ValueError("Проверьте доли и число разных заявок (минимум 3)")
    val, test = set(keys[:a]), set(keys[a:a+b])
    result = {"train": [], "validation": [], "test": []}
    for row in rows:
        q = row["query"]
        result["validation" if q in val else "test" if q in test else "train"].append(row)
    return result


def prepare() -> None:
    cfg = config()
    DATA.mkdir(parents=True, exist_ok=True)
    for name, rows in split(read_rows(cfg), cfg).items():
        (DATA / f"{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
        logging.info("%s: %d строк, %d заявок", name, len(rows), len({r["query"] for r in rows}))


def load_rows(name: str) -> list[dict]:
    path = DATA / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError("Сначала запустите scripts/prepare_data.py")
    return json.loads(path.read_text(encoding="utf-8"))
