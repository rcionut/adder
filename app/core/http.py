from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.errors import (
    BrokerUnavailableError,
    ConflictError,
    DatabaseError,
    InvalidStateError,
    NotFoundError,
    ScheduleError,
    ValidationError,
)
from app.schemas.common import ErrorCode, ErrorResponse


def _json(status: int, code: ErrorCode, message: str, detail: Any = None) -> JSONResponse:
    return JSONResponse(
        content=ErrorResponse(code=code, message=message, detail=detail).model_dump(),
        status_code=status,
    )


def init_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(NotFoundError)
    async def _nf(_: Request, exc: NotFoundError) -> JSONResponse:
        return _json(404, ErrorCode.NOT_FOUND, str(exc))

    @app.exception_handler(ConflictError)
    async def _conflict(_: Request, exc: ConflictError) -> JSONResponse:
        return _json(409, ErrorCode.CONFLICT, str(exc))

    @app.exception_handler(InvalidStateError)
    async def _invalid(_: Request, exc: InvalidStateError) -> JSONResponse:
        return _json(409, ErrorCode.INVALID_STATE, str(exc))

    @app.exception_handler(BrokerUnavailableError)
    async def _broker(_: Request, exc: BrokerUnavailableError) -> JSONResponse:
        return _json(503, ErrorCode.SERVICE_UNAVAILABLE, str(exc) or "Broker unavailable.")

    @app.exception_handler(DatabaseError)
    async def _db(_: Request, exc: DatabaseError) -> JSONResponse:
        return _json(500, ErrorCode.INTERNAL_ERROR, "Database error.", detail=str(exc))

    @app.exception_handler(ValidationError)
    async def _val(_: Request, exc: ValidationError) -> JSONResponse:
        return _json(400, ErrorCode.BAD_REQUEST, str(exc))

    @app.exception_handler(ScheduleError)
    async def _sched(_: Request, exc: ScheduleError) -> JSONResponse:
        return _json(400, ErrorCode.BAD_REQUEST, str(exc))

    @app.exception_handler(Exception)  # final safety net
    async def _fallback(_: Request, exc: Exception) -> JSONResponse:
        # Avoid leaking internals; details can go to logs instead.
        return _json(500, ErrorCode.INTERNAL_ERROR, "Unexpected server error.")
