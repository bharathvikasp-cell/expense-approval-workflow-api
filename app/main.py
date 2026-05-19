import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.responses import Response

from app.api.routes import expenses, health
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import Base, engine

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Workflow-driven internal API for employee expense claims, approvals, audit trails, and risk-based routing.",
)


@app.middleware("http")
async def timing_middleware(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time-Ms"] = str(round((time.perf_counter() - started) * 1000, 2))
    logger.info("request_completed", extra={"method": request.method, "path": request.url.path, "status_code": response.status_code})
    return response


app.include_router(health.router, prefix="/api/v1")
app.include_router(expenses.router, prefix="/api/v1")
