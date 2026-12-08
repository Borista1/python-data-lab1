# География и население · лабораторные работы 1–4

Проект обрабатывает 11 061 987 объектов GeoNames. World Cities связывает коды стран и даёт размер каталога городов. World Population добавляет континент, площадь и численность страны в 2022 году. Для анализа и моделирования используется воспроизводимая выборка из 30 000 населённых пунктов с зарегистрированным положительным населением.

[Открыть обзор в Google Colab](https://colab.research.google.com/github/Borista1/python-data-lab1/blob/main/notebooks/00_colab_overview.ipynb) · [Скачать исходные CSV одним архивом](https://github.com/Borista1/python-data-lab1/releases/download/datasets-v1/sources.zip) · [Отчёты Word](docs/reports/)

| Работа | Что проверить |
|---|---|
| 1. Обработка | [Размеры и скорость форматов](notebooks/01_overview.ipynb), [очистка и соединение](notebooks/02_cleaning.ipynb), [паспорт источников](DATASET.md) |
| 2. Разведочный анализ | [Распределение, группы, даты, аномалии и шесть графиков](notebooks/03_eda.ipynb) |
| 3. Статистика и модели | [Гипотезы](notebooks/04_stats.ipynb), [временной ряд](notebooks/05_series.ipynb), [признаки](notebooks/06_features.ipynb), [кластеры](notebooks/07_clusters.ipynb), [модели](notebooks/08_models.ipynb) |
| 4. Приложение | [API](src/api/main.py), [клиент Tkinter](src/desktop/app.py), [тесты](tests/test_api.py) |

## Установка и данные

Нужны Git, Python 3.12 и Poetry 2.x. В Windows Tkinter входит в стандартную установку Python. В Ubuntu/Debian для окна нужен пакет `python3-tk`. Для полного запуска предусмотрите около 5 ГБ свободного места с SQLite. PostgreSQL потребует дополнительного места.

```shell
git clone https://github.com/Borista1/python-data-lab1.git
cd python-data-lab1
poetry install
poetry run python -m src.sources
poetry run python -m src.pipeline
poetry run python -m src.features
poetry run python -m src.models
```

Загрузчик проверяет SHA-256 каждого файла. Если уже есть три исходных CSV, их можно положить в `data/raw/`. Очистка пишет `data/processed/clean.parquet`, витрина — `data/processed/features.parquet`, обучение — файлы в `models/`. Для быстрой проверки очистки команда `poetry run python -m src.pipeline --sample` сохраняет первые 5000 строк отдельно в `data/interim/demo.parquet`. Характеристики выборки и входные поля перечислены в [словаре признаков](FEATURES.md).

Блокноты открываются командой `poetry run jupyter lab`. Выполняйте ячейки сверху вниз. Обзор Colab самостоятельно получает код и сырьё. Полная локальная обработка выполняется командами выше.

## Базы данных

```shell
poetry run python -m src.db
```

Команда создаёт SQLite в `data/processed/geonames.db`. Для PostgreSQL скопируйте `.env.example` в `.env`, укажите PG_HOST, PG_PORT, PG_DB, PG_USER и PG_PASSWORD для своей учебной базы и выполните `poetry run python -m src.db --postgres`. Пользователю БД нужны права на создание схемы. Повторный запуск обновляет таблицы places, countries и continents внутри схемы python_geo_lab.

## API и окно

В одном терминале запустите сервер, затем откройте [интерактивную документацию](http://127.0.0.1:8000/docs).

```shell
poetry run uvicorn src.api.main:app
```

Во втором терминале из того же каталога запустите окно.

```shell
poetry run python -m src.desktop.app
```

![Окно GeoNames с ответом на прогноз](docs/desktop.png)

Введите название, код страны ISO2, тип населённого пункта и координаты. Высоту можно оставить пустой. «Прогноз» возвращает оценку числа жителей. «Статистика» использует английское название континента, например Europe. Показатель относится к выборке населённых пунктов с известным населением.

На отложенных странах градиентный бустинг дал F1 macro 0,634 для класса «от 10 000 жителей» при базовом 0,439. Для регрессии MAE бустинга составила 21 613 жителей при базовой 21 396. Наибольшая абсолютная ошибка пришлась на Мельбурн. Ответ API служит учебной демонстрацией модели.

## Проверка и частые ошибки

```shell
poetry run pytest -q
```

- Если занят порт 8000, остановите прежний сервер или укажите `--port 8001` и задайте клиенту `API_URL=http://127.0.0.1:8001` в окружении.
- При HTTP 503 для прогноза выполните сборку витрины и моделей, затем перезапустите сервер. Артефакты загружаются при старте.
- При ошибке импорта Tkinter проверьте `poetry run python -m tkinter`. Для запуска окна в Linux нужен графический сеанс.
- Закройте программы, читающие clean.parquet, перед повторной полной сборкой в Windows.
