"""Shared microservice template for NovaMart services.

Exposes:
- Standard Prometheus metrics matching RE2-OB:
    - http_request_duration_seconds (Histogram: service, method, endpoint, status_code)
    - http_requests_total (Counter: service, method, endpoint, status_code)
    - http_requests_in_flight (Gauge: service)
- GET /health: Health probe
- GET /metrics: Prometheus scrape endpoint
- POST /admin/fault: Controlled fault injection switches (delay, error, memory, cpu)
- GET /admin/fault: Current fault status
"""

import asyncio
import logging
import os
import re
import threading
import time
from typing import Any, Callable, Dict, List, Optional
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)
from pydantic import BaseModel

logger = logging.getLogger("service_template")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s")

# Global memory holder for leak simulations
_memory_hog: List[bytes] = []

# Global thread reference for CPU stress
_cpu_stress_thread: Optional[threading.Thread] = None
_cpu_stress_active: bool = False

# Prometheus metrics matching metric_schema.yaml
LATENCY_BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]

HTTP_REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "Request latency in seconds",
    ["service", "method", "endpoint", "status_code"],
    buckets=LATENCY_BUCKETS,
)

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["service", "method", "endpoint", "status_code"],
)

HTTP_REQUESTS_IN_FLIGHT = Gauge(
    "http_requests_in_flight",
    "Number of HTTP requests currently being processed",
    ["service"],
)


class FaultConfig(BaseModel):
    delay_ms: float = 0.0
    error_rate: float = 0.0  # 0.0 to 1.0
    leak_mb: int = 0
    cpu_burn: bool = False
    cpu_duration_s: float = 30.0


class FaultState:
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.delay_ms = float(os.getenv("FAULT_DELAY_MS", "0.0"))
        self.error_rate = float(os.getenv("FAULT_ERROR_RATE", "0.0"))
        self.cpu_active = False

    def to_dict(self) -> Dict[str, Any]:
        global _memory_hog, _cpu_stress_active
        return {
            "service": self.service_name,
            "delay_ms": self.delay_ms,
            "error_rate": self.error_rate,
            "allocated_mb": len(_memory_hog) * 10,
            "cpu_burn_active": _cpu_stress_active,
        }


def _normalize_path(path: str) -> str:
    """Normalize dynamic URL segments to avoid high cardinality."""
    path = re.sub(r"/[0-9a-fA-F-]{36}", "/{uuid}", path)
    path = re.sub(r"/[0-9]+", "/{id}", path)
    return path


def _burn_cpu(duration: float):
    global _cpu_stress_active
    _cpu_stress_active = True
    end_time = time.time() + duration
    try:
        while time.time() < end_time and _cpu_stress_active:
            # CPU intensive busy loop
            _ = [x * x for x in range(10000)]
    finally:
        _cpu_stress_active = False


def create_app(service_name: str, **kwargs) -> FastAPI:
    """Creates and configures a standardized FastAPI microservice app."""
    app = FastAPI(title=f"NovaMart - {service_name}", **kwargs)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    fault_state = FaultState(service_name)

    @app.middleware("http")
    async def metrics_and_faults_middleware(request: Request, call_next: Callable):
        path = request.url.path

        # Pass-through monitoring endpoints without instrumenting to avoid scrape self-bias
        if path in ("/metrics", "/health", "/admin/fault"):
            return await call_next(request)

        normalized_endpoint = _normalize_path(path)
        method = request.method

        # 1. Fault Injection: Delay
        if fault_state.delay_ms > 0:
            await asyncio.sleep(fault_state.delay_ms / 1000.0)

        # 2. Fault Injection: Error rate
        if fault_state.error_rate > 0:
            import random
            if random.random() < fault_state.error_rate:
                HTTP_REQUESTS_TOTAL.labels(
                    service=service_name,
                    method=method,
                    endpoint=normalized_endpoint,
                    status_code="500",
                ).inc()
                return Response(
                    content=b'{"error": "Simulated fault injected 500 error"}',
                    status_code=500,
                    media_type="application/json",
                )

        # Normal request execution with Prometheus telemetry tracking
        HTTP_REQUESTS_IN_FLIGHT.labels(service=service_name).inc()
        start_time = time.time()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception:
            status_code = 500
            raise
        finally:
            duration = time.time() - start_time
            HTTP_REQUESTS_IN_FLIGHT.labels(service=service_name).dec()
            HTTP_REQUESTS_TOTAL.labels(
                service=service_name,
                method=method,
                endpoint=normalized_endpoint,
                status_code=str(status_code),
            ).inc()
            HTTP_REQUEST_DURATION.labels(
                service=service_name,
                method=method,
                endpoint=normalized_endpoint,
                status_code=str(status_code),
            ).observe(duration)

    @app.get("/health")
    async def health_check():
        return {"status": "ok", "service": service_name}

    @app.get("/metrics")
    async def get_metrics():
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.get("/admin/fault")
    async def get_fault_status():
        return fault_state.to_dict()

    @app.post("/admin/fault")
    async def configure_fault(config: FaultConfig):
        global _memory_hog, _cpu_stress_thread, _cpu_stress_active

        fault_state.delay_ms = config.delay_ms
        fault_state.error_rate = config.error_rate

        # Memory leak simulation (allocate blocks of 10 MB)
        if config.leak_mb > 0:
            blocks = max(1, config.leak_mb // 10)
            for _ in range(blocks):
                _memory_hog.append(b"0" * (10 * 1024 * 1024))
        elif config.leak_mb < 0:
            # Free memory
            _memory_hog.clear()

        # CPU burn simulation
        if config.cpu_burn:
            if not _cpu_stress_active:
                _cpu_stress_thread = threading.Thread(
                    target=_burn_cpu, args=(config.cpu_duration_s,), daemon=True
                )
                _cpu_stress_thread.start()
        else:
            _cpu_stress_active = False

        return {
            "status": "updated",
            "current_state": fault_state.to_dict(),
        }

    return app
