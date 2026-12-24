import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.evaluate import evaluate

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        evaluate()
    except Exception as exc:
        logging.error("%s: %s", type(exc).__name__, exc)
        sys.exit(1)
