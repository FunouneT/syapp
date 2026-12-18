# syapp

Приложение для учёта личных финансов (счета, категории, транзакции).

**Стек:** FastAPI, PostgreSQL, Apache Kafka (KRaft), ClickHouse, Docker Compose, Pytest, GitHub Actions.

## Запуск в Docker

1. Скопировать переменные окружения:
```bash
cp .env.example .env
```
*(В PowerShell: `Copy-Item .env.example .env`)*

2. Собрать и поднять все контейнеры (`app`, `postgres`, `kafka`, `clickhouse`):
```bash
docker compose up -d --build
```
*(Повторный запуск без пересборки: `docker compose up -d`)*

3. Создать таблицы в PostgreSQL (при первом запуске):
```bash
docker compose exec app python -c "from syapp.database import create_tables; create_tables()"
```
*(Когда появятся миграции Alembic: `что-то`)*

## Проверка работы и логов

* Статус контейнеров (у всех должно быть `healthy`):
```bash
docker compose ps
```

* Быстрая проверка портов из терминала:
```bash
curl http://localhost:8000/health
curl http://localhost:8123/ping
```

* Ссылки в браузере:
  * Главная страница: `http://localhost:8000/`
  * Swagger UI (API): `http://localhost:8000/docs`
  * Healthcheck: `http://localhost:8000/health`


## Остановка Docker

* Остановить контейнеры (данные в базе сохранятся):
```bash
docker compose down
```

* Остановить контейнеры и полностью очистить базы (volumes):
```bash
docker compose down -v
```

## Тесты и линтер

Запуск локально из `.venv`:
```bash
pip install -r requirements.txt
pytest -v
ruff check tests
```

В `.github/workflows/ci.yml` настроен GitHub Actions: при `push` и Pull Request автоматически прогоняются `ruff`, `pytest` (с PostgreSQL) и сборка `Dockerfile`.