from __future__ import annotations
from celery import Celery
from app.core.config import Settings

# from app.worker import tasks as _register_tasks  # noqa: F401

_settings = Settings()

celery_app = Celery(
    "adder-worker",
    broker=_settings.celery_broker_url,
    backend=_settings.celery_result_backend,
    include=["app.worker.tasks"],  # <-- ensure tasks module is imported/registered
)

# Optional but harmless: autodiscover any "tasks.py" in these packages
celery_app.autodiscover_tasks(["app.worker"])

celery_app.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_time_limit=60,
    task_soft_time_limit=30,
    beat_schedule={
        "scan-due-schedules-every-30s": {
            "task": "app.worker.tasks.scan_due",
            "schedule": 30.0,
        }
    },
)
