from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from prometheus_client import Counter, Histogram, generate_latest

from app.core.config import get_settings
from app.core.database import init_db
from app.core.logging_config import configure_logging
from app.core.rate_limit import rate_limiter
from app.routers import ai, auth, consents, emergency, patients, portals, records
from app.services.dependencies import get_client_ip

configure_logging()
settings = get_settings()

REQUEST_COUNT = Counter("medibridge_http_requests_total", "Total HTTP requests", ["method", "path", "status"])
REQUEST_LATENCY = Histogram("medibridge_http_request_duration_seconds", "HTTP request latency", ["method", "path"])


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.validate_production_readiness()
    init_db()
    yield


app = FastAPI(
    title="Medical Report Storage System API",
    version=settings.APP_VERSION,
    description=(
        "One Patient. One Identity. One Connected Health History.\n\n"
        "Modular Unified Healthcare Record Management API featuring patient-controlled consent, "
        "private medical document storage, OCR extraction pipeline, source-linked AI Health Passport, "
        "emergency QR profile, HL7 FHIR R4 interoperability, and ABDM sandbox adapter."
    ),
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With"],
)


@app.middleware("http")
async def security_headers_and_metrics(request: Request, call_next):
    start = time.perf_counter()
    path = request.url.path

    # Global per-IP rate limiting (skip health/metrics)
    if path not in ("/health", "/metrics", "/api/v1/health"):
        try:
            rate_limiter.check(f"global:{get_client_ip(request)}", max_requests=settings.RATE_LIMIT_REQUESTS_PER_MINUTE, window_seconds=60)
        except Exception as exc:
            status_code = getattr(exc, "status_code", 429)
            detail = getattr(exc, "detail", "Rate limit exceeded.")
            return JSONResponse(status_code=status_code, content={"detail": detail})

    response = await call_next(request)
    elapsed = time.perf_counter() - start

    REQUEST_COUNT.labels(request.method, path[:80], str(response.status_code)).inc()
    REQUEST_LATENCY.labels(request.method, path[:80]).observe(elapsed)

    # Security hardening headers & request correlation ID
    response.headers["X-Request-ID"] = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; base-uri 'self'"
    response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    return response


@app.get("/health", tags=["System"])
@app.get("/api/v1/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "service": "medibridge-api",
        "version": settings.APP_VERSION,
        "env": settings.APP_ENV,
        "ai_provider": settings.AI_PROVIDER,
        "abdm_mode": settings.ABDM_MODE,
        "storage_backend": settings.STORAGE_BACKEND,
    }


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics():
    return PlainTextResponse(generate_latest().decode("utf-8"), media_type="text/plain")


API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(patients.router, prefix=API_PREFIX)
app.include_router(records.router, prefix=API_PREFIX)
app.include_router(consents.router, prefix=API_PREFIX)
app.include_router(emergency.router, prefix=API_PREFIX)
app.include_router(ai.router, prefix=API_PREFIX)
app.include_router(portals.router, prefix=API_PREFIX)
