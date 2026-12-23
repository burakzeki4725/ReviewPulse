import os
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from . import admin, analytics_routes, project_routes, review_routes, task_routes
from .auth import current_user
from .auth import router as auth_router
from .lifecycle import initialize
from .review_routes import reviews as reviews  # Offline D4 analysis entry point.
from .seed import DATA_DIR as DATA
from .services.jobs import start_scheduler

__all__ = ["app", "DATA", "reviews"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    await run_in_threadpool(initialize)
    scheduler = start_scheduler()
    try:
        yield
    finally:
        if scheduler:
            await run_in_threadpool(scheduler.shutdown)


app = FastAPI(
    title="ReviewPulse API",
    version="0.3.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
api = APIRouter(dependencies=[Depends(current_user)])


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Do not echo submitted values or secrets in validation responses.
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
                for error in exc.errors()
            ]
        },
    )


@api.get("/openapi.json", include_in_schema=False)
def schema():
    return app.openapi()


@api.get("/docs", include_in_schema=False)
def docs():
    return get_swagger_ui_html(openapi_url="/openapi.json", title=app.title)


@api.get("/health")
def health():
    return {"status": "ok", "mode": "demo"}


local_origins = [
    f"http://{host}:{port}"
    for host in ("localhost", "127.0.0.1")
    for port in (3000, 3001)
]
configured_origins = [
    item.strip()
    for item in os.getenv("REVIEWPULSE_CORS_ORIGINS", "").split(",")
    if item.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=configured_origins or local_origins,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "PUT"],
    allow_headers=["Content-Type", "Authorization"],
)

for router in (
    auth_router,
    api,
    project_routes.router,
    project_routes.scoped,
    review_routes.router,
    task_routes.router,
    analytics_routes.router,
    admin.router,
):
    app.include_router(router)
