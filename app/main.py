import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from .database import Base, engine
from .metrics import LATENCY, REQUESTS, metrics_response
from .routes import router

__version__ = "0.3.0"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="SeqEdit API",
    description="Редактор диаграмм последовательности: проекты, диаграммы, проверка, экспорт",
    version=__version__,
    lifespan=lifespan,
)


@app.middleware("http")
async def collect_metrics(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    route = request.scope.get("route")
    path = getattr(route, "path", request.url.path)
    if path != "/metrics":
        REQUESTS.labels(request.method, path, response.status_code).inc()
        LATENCY.labels(request.method, path).observe(time.perf_counter() - started)
    return response


app.include_router(router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/metrics")
def metrics():
    return metrics_response()
