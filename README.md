# SeqEdit — редактор диаграмм последовательности

REST-прототип для варианта № 9 дисциплины «Технологии разработки программных средств»:
проекты, диаграммы, участники, сообщения, проверка корректности и экспорт в PlantUML.

## Запуск

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\uvicorn app.main:app --reload
```

Swagger UI: http://localhost:8000/docs

## Тесты

```bash
.venv\Scripts\pytest -q
.venv\Scripts\pytest -q -m "not integration"
.venv\Scripts\pytest -q -m integration
```

## Docker

```bash
docker compose up -d --build
docker compose ps
curl http://localhost:8000/health
```

Prometheus: http://localhost:9090, Grafana: http://localhost:3000 (admin / admin).

## Структура

- `app/models.py` — 7 таблиц SQLAlchemy;
- `app/routes.py` — 17 маршрутов;
- `app/main.py` — точка входа, `/health` и `/metrics`;
- `app/services.py` — проверка корректности и рендеринг PlantUML;
- `tests/` — 26 тестов: 7 модульных, 16 API, 3 интеграционных;
- `.github/workflows/ci.yml` — lint, test, build.
