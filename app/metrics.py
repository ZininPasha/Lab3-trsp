from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

REQUESTS = Counter(
    "seqedit_requests_total",
    "Всего HTTP-запросов",
    ["method", "path", "status"],
)
LATENCY = Histogram(
    "seqedit_request_seconds",
    "Длительность HTTP-запроса",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)
VALIDATIONS = Counter(
    "seqedit_validations_total",
    "Проверки корректности диаграмм",
    ["result"],
)
EXPORTS = Counter(
    "seqedit_exports_total",
    "Экспорты диаграмм",
    ["format"],
)


def metrics_response() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
