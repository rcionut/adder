# Adder Cluster (FastAPI + Celery + Redis + Postgres)

## One-command setup

```bash
docker compose up --build
```

This will:
- start Postgres & Redis
- run Alembic migrations (`migrate` service)
- boot the API at http://localhost:8000/docs
- start Celery worker & Celery beat
- start Flower at http://localhost:5555

## Endpoints

- `POST /tasks` — create an addition task
- `GET /tasks/{id}` — read a task
- `DELETE /tasks/{id}` — delete a task
- `GET /results/by-task/{id}` — fetch persisted task result
- `POST /schedules` — create a ONE_OFF or CRON schedule
- `DELETE /schedules/{id}` — delete a schedule

## Examples

Create a task:
```bash
curl -s POST localhost:8000/tasks -H 'content-type: application/json'   -d '{"a":"41","b":"1","idempotency_key":"demo:41:1","priority":0}'
```

Create a ONE_OFF schedule:
```bash
curl -s POST localhost:8000/schedules -H 'content-type: application/json'   -d '{"kind":"ONE_OFF","a":"2","b":"3","run_at":"2025-10-01T10:00:00Z"}'
```

Create a CRON schedule (every minute):
```bash
curl -s POST localhost:8000/schedules -H 'content-type: application/json'   -d '{"kind":"CRON","a":"5","b":"7","cron":"* * * * *"}'
```
