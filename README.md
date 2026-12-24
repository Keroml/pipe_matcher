# Поиск замены трубы (MVP)

Учебный проект на Python и Streamlit: по тексту заявки подбирается до трёх
замен из справочника поставщика.

**Метод:** TF-IDF по символьным 2–4-граммам + косинусный kNN, с поправками
на диаметр, группу прочности, класс и бесшовность (`ranking: support`).
Экспериментальные ветки — обратимые шаблоны и технические признаки — в прод
не подключены.

**Python:** 3.12 x64. **Порт:** 8522.

## Что в репозитории

- `app.py`, `interface.py`, `main.py` — веб-интерфейс и запуск.
- `src/` — ядро: `preprocess.py` (чтение Excel, нормализация, split),
  `train.py` (fit/train/load_model), `predict.py` (поиск и ранжирование),
  `attributes.py` (размер, группа, класс), `heuristics.py` (диаметр, rerank),
  `evaluate.py` (метрики), `templates.py` (эксперимент: шаблоны).
- `scripts/` — подготовка, обучение, оценка, эксперименты.
- `tests/` — unittest, включая `AppTest` для `app.py`.
- `config.yaml` — пути к книгам, листы, колонки, параметры.
- `artifacts/` — обученный индекс `model.pkl` и отчёты оценки
  (`evaluation_report.json`, `ranking_validation.json` и т.д.).
- `EXPERIMENTS.md`, `docs_DEPLOYMENT.md`, `docs_USER_GUIDE.md` — проверка
  по ТЗ, развёртывание, инструкция оператора.

**Не входит** (в `.gitignore`): `data/raw/` (исходные книги Excel),
`data/processed/` (промежуточные JSON), `.venv/`, `artifacts/` (если не
коммитится), `sample/`.

## Локальный запуск

1. Установите зависимости:

`py -3.12 -m venv .venv`

`.venv\Scripts\Activate.ps1`

`python -m pip install --upgrade pip`

`pip install -r requirements.txt`

2. Соберите индекс (нужны книги Excel по путям из `config.yaml`):

`python scripts\prepare_data.py`

`python scripts\train_model.py`

`python scripts\evaluate_model.py`

3. Запустите:

`python main.py`

или

`streamlit run app.py --server.address=127.0.0.1 --server.port=8522`

Откроется `http://127.0.0.1:8522`. Если `artifacts/model.pkl` уже есть,
шаг 2 можно пропустить.

Подробности — в `docs_DEPLOYMENT.md`. Инструкция оператора — в
`docs_USER_GUIDE.md`. Результаты оценки — в `EXPERIMENTS.md`.

## Тесты

`python -m unittest discover -s tests`

Тесты логики не требуют исходных книг Excel. `test_interface.py` поднимает
`app.py` через `AppTest` и проверяет демо-запрос и запрос с низкой
уверенностью; для него нужен `artifacts/model.pkl`.