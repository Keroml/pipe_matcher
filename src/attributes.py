from functools import lru_cache
import re


@lru_cache(maxsize=4096)
def attributes(text: str) -> tuple:
    """Извлекаем признаки из уже нормализованного текста."""
    size = re.search(r"(\d+(?:\.\d+)?)\*(\d+(?:\.\d+)?)", text)
    group = re.search(r"\b(?:группа\s*|и)(\d+)\b", text)
    strength = re.search(r"(?:^|[^а-яa-z])[кk]\s*(\d{2})\b", text)
    return (tuple(map(float, size.groups())) if size else None,
            group[1] if group else None, strength[1] if strength else None)


def adjustment(query: str, source: str, candidate: str, mode: str) -> float:
    if mode == "baseline":
        return 0.0
    size, group, strength = attributes(query)
    dims, g, k = attributes(candidate)
    if size and dims and size[0] != dims[0]:
        return 0.0
    value = 0.65 if size and size == dims else 0.0
    if mode == "size":
        return value
    _, sg, sk = attributes(source)
    if group:
        value += 0.35 if group == (g or sg) else -0.35
    elif g or sg:
        value -= 0.25
    if strength:
        value += 0.35 if strength == (k or sk) else -0.35
    return value
