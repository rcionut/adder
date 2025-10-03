from __future__ import annotations

import uvicorn
from fastapi import FastAPI

from app.api.routes import tasks as tasks_router
from app.api.routes import schedules as schedules_router
from app.api.routes import results as results_router
from app.core.config import Settings
from app.core.http import init_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.db.session import init_engine


def create_app() -> FastAPI:
    settings = Settings()
    configure_logging(settings.log_level)
    logger = get_logger(__name__)
    logger.info("api.starting")

    init_engine(settings)

    app = FastAPI(title=settings.api_title)
    init_exception_handlers(app)
    app.include_router(tasks_router.router)
    app.include_router(results_router.router)
    app.include_router(schedules_router.router)
    return app


app = create_app()

if __name__ == "__main__":
    settings = Settings()
    uvicorn.run("app.main:app", host=settings.api_host, port=settings.api_port, reload=True)
