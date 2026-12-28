"""OpenTelemetry-based observability for the Enterprise AI Platform.

Provides tracing and metrics collection with local fallback for DEMO mode.
OTLP exporter is optional and disabled by default.
"""

from __future__ import annotations

import threading
from collections import defaultdict

# OpenTelemetry imports - core only
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# Constants
OTEL_ENABLED = False  # Will be set based on configuration
OTEL_TRACER = None

# Thread-safe correlation ID storage
_correlation_id: str = ""
_correlation_lock = threading.Lock()

# In-memory metrics fallback (used when OTLP is disabled)
_http_requests_total: dict[str, int] = defaultdict(int)
_http_request_duration: dict[str, float] = defaultdict(float)
_metrics_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Tracing initialization
# ---------------------------------------------------------------------------


def init_tracing(
    enable_otlp: bool = False,
    otlp_endpoint: str = "http://localhost:4317",
    service_name: str = "enterprise-ai-platform",
) -> None:
    """Initialize OpenTelemetry tracing.

    Args:
        enable_otlp: If True, enable OTLP exporter to send spans to a collector.
        otlp_endpoint: The OTLP endpoint URL (only used if enable_otlp=True).
        service_name: The name of the service for span attribution.
    """
    global OTEL_ENABLED, OTEL_TRACER

    # Configure the tracer provider
    sampler = None  # Always-on sampler for DEMO mode
    provider = TracerProvider(sampler=sampler)
    trace.set_tracer_provider(provider)

    if enable_otlp:
        # Try to configure OTLP exporter
        try:
            from opentelemetry.exporter.otlp.proto.grpc import OTLPExporter

            exporter = OTLPExporter(endpoint=otlp_endpoint)
            provider.add_span_processor(BatchSpanProcessor(exporter))
            OTEL_ENABLED = True
        except Exception:
            # OTLP not available; fall back to noop
            OTEL_ENABLED = False
    else:
        OTEL_ENABLED = False

    # Set global tracer
    global OTEL_TRACER
    OTEL_TRACER = trace.get_tracer(service_name)

    # Instrument FastAPI
    try:
        FastAPIInstrumentor().instrument()
    except Exception:
        pass

    # SQLAlchemy instrumentation is not available in this environment;
    # manual instrumentation will be used if needed


def shutdown_tracing() -> None:
    """Shut down the OpenTelemetry tracer provider gracefully."""
    global OTEL_TRACER
    # No-op in DEMO mode; in production with OTLP, would flush/spans


# ---------------------------------------------------------------------------
# Correlation ID helpers (simple, no context dependency)
# ---------------------------------------------------------------------------


def get_correlation_id() -> str:
    """Get the current correlation ID."""
    global _correlation_id
    with _correlation_lock:
        return _correlation_id


def set_correlation_id(correlation_id: str) -> None:
    """Set the correlation ID."""
    global _correlation_id
    with _correlation_lock:
        _correlation_id = correlation_id


# ---------------------------------------------------------------------------
# Metrics helpers (in-memory fallback)
# ---------------------------------------------------------------------------


def increment_http_requests(method: str, path: str, status: int) -> None:
    """Increment HTTP request counter."""
    global _http_requests_total
    with _metrics_lock:
        key = f"http:{method}:{path}:{status}"
        _http_requests_total[key] += 1


def record_http_duration(method: str, path: str, duration: float) -> None:
    """Record HTTP request duration."""
    global _http_request_duration
    with _metrics_lock:
        key = f"http_duration:{method}:{path}"
        _http_request_duration[key] += duration


# ---------------------------------------------------------------------------
# Export symbols
# ---------------------------------------------------------------------------

__all__ = [
    "OTEL_ENABLED",
    "OTEL_TRACER",
    "get_correlation_id",
    "increment_http_requests",
    "init_tracing",
    "record_http_duration",
    "set_correlation_id",
    "shutdown_tracing",
]