# Руководство по развёртыванию

## Требования

Windows 10/11, Python 3.12 x64 (с Python Launcher), ОЗУ от 4 ГБ, ~1 ГБ на
диске. Исходные книги Excel (`data/raw/2022год_НГП.xlsx`,
`data/raw/2023год_НГП.xlsx`) в репозиторий не входят — нужны только для
сборки индекса. Обученный индекс `artifacts/model.pkl` можно положить
готовым, тогда книги не нужны.

## Установка

В папке проекта, в терминале PyCharm (команды по одной):

`py -3.12 -m venv .venv`

`.venv\Scripts\Activate.ps1`

`python -m pip install --upgrade pip`

`pip install -r requirements.txt`

Если PowerShell блокирует активацию:

`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

В PyCharm подключите интерпретатор `.venv\Scripts\python.exe`
(Settings → Python Interpreter → Add → Existing).

Проверка:

`python -c "import streamlit, sklearn, pandas, joblib, openpyxl, yaml; print('всё установлено')"`

`python -m pip check`

`python -m unittest discover -s tests`

## Подготовка данных и сборка индекса

Нужны книги по путям из `config.yaml` (`files`, `sheets`, `input_column`,
`target_column`):

`python scripts\prepare_data.py`

`python scripts\train_model.py`

`python scripts\evaluate_model.py`

`prepare_data.py` нормализует запросы, объединяет допустимые ответы и делит
уникальные заявки с seed 42. `train_model.py` строит TF-IDF и kNN,
сохраняет `artifacts/model.pkl`. `evaluate_model.py` пишет
`artifacts/evaluation_report.json`. Если `artifacts/model.pkl` уже есть,
этот шаг можно пропустить.

## Оценка и эксперименты

`python scripts\compare_ranking.py # сравнение режимов на validation`

`python scripts\template_experiment.py validation # выбор режима шаблонов`

`python scripts\template_experiment.py test # итог на test`

`python scripts\technical_experiment.py validation # выбор режима technical`

`python scripts\technical_experiment.py test # итог на test`

Эксперименты требуют `ranking: support` в `config.yaml` и сохранённого
`artifacts/template_validation.json` / `technical_validation.json` (их
пишет validation-стадия). При изменении кода, конфига или train-данных
signature не совпадёт — перезапустите validation.

## Запуск приложения

`streamlit run app.py --server.address=127.0.0.1 --server.port=8522`

Откроется `http://127.0.0.1:8522`. Или `python main.py` — он проверяет
health-check и открывает браузер, если сайт уже работает.

## Воспроизводимость

Версии зафиксированы в `requirements.txt` (pandas 2.2.3, scikit-learn 1.6.1,
streamlit 1.45.1, openpyxl 3.1.5, PyYAML 6.0.2, joblib 1.2–2).
`config.yaml` фиксирует `random_state: 42`, доли 0.15/0.15, `ngram_range:
[2, 4]`, `confidence_threshold: 0.35`, `seamless_boost: 0.05`,
`ranking: support`. Запускайте из корня проекта.

## Типичные проблемы

| Проблема | Решение |
|---|---|
| `py -3.12` не найден | Python 3.12 не установлен или без Launcher. Поставьте с python.org |
| `Activate.ps1` заблокирован | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| `No module named streamlit` | Не тот интерпретатор: активируйте `.venv` |
| `FileNotFoundError: Сначала запустите scripts/train_model.py` | Нет `artifacts/model.pkl`. Выполните подготовку и обучение |
| `FileNotFoundError` в `read_rows` | Нет книг по путям из `config.yaml`. Положите `data/raw/2022год_НГП.xlsx` и `data/raw/2023год_НГП.xlsx` |
| `Проверьте выборки` / `Пересечение` | Данные пересеклись после правок. Перезапустите `prepare_data.py` |
| `Изменились код, параметры или обучающие данные` | Перезапустите validation-стадию эксперимента |
| Порт 8522 занят | Остановите предыдущий экземпляр (`Ctrl+C`) или `--server.port 8530` |