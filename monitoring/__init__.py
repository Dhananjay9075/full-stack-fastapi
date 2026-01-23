"""
Comprehensive Monitoring and Alerting System for Full Stack FastAPI

This package provides enterprise-grade observability features for FastAPI applications:
- Thread-safe metrics collection (counters, gauges, histograms, timers)
- Rule-based alerting with configurable severity levels and cooldowns
- Multi-dimensional health assessment with scoring
- FastAPI-specific middleware and dependency injection
- Comprehensive error handling and logging
- RESTful monitoring endpoints integration

Main Components:
- MetricsRegistry: Core metrics collection and storage with HTTP tracking
- AlertManager: Rule-based alerting system with background monitoring
- HealthChecker: Multi-dimensional health monitoring with async support
- FastAPIMetricsMiddleware: Automatic HTTP metrics collection
- MetricsConfig: FastAPI-optimized alert rules and thresholds

Usage:
    from monitoring import (
        increment_counter, set_gauge, record_histogram, record_timer,
        start_monitoring, get_metrics_snapshot, get_health_snapshot,
        FastAPIMetricsMiddleware, lifespan
    )

    # In FastAPI app
    app = FastAPI(lifespan=lifespan)
    app.add_middleware(FastAPIMetricsMiddleware)

    # Record metrics
    increment_counter("api_requests_total", labels={"endpoint": "/api/v1/data"})
    set_gauge("active_connections", 42)
    record_histogram("request_duration", 0.234)

Author: Full Stack FastAPI Development Team
License: MIT License
Version: 1.0.0
"""

from .metrics import (
    MetricsRegistry,
    AlertManager,
    HealthChecker,
    AlertSeverity,
    HealthStatus,
    AlertRule,
    Alert,
    HealthCheck,
    FastAPIMetricsMiddleware,
    increment_counter,
    set_gauge,
    record_histogram,
    record_timer,
    time_function,
    start_monitoring,
    stop_monitoring,
    get_metrics_snapshot,
    get_alerts_snapshot,
    get_health_snapshot,
    get_async_health_snapshot,
    get_registry,
    get_alert_manager,
    get_health_checker,
    get_metrics_registry,
    get_alert_manager_dep,
    get_health_checker_dep,
    lifespan,
)

from .metrics_config import (
    FastAPIMetricsConfig,
    FASTAPI_ALERT_RULES,
    get_http_performance_alerts,
    get_database_alerts,
    get_security_alerts,
    get_resource_alerts,
    get_api_reliability_alerts,
    get_scalability_alerts,
    create_fastapi_alert_rule,
    create_database_health_check,
    create_redis_health_check,
    create_external_api_health_check,
)

__version__ = "1.0.0"
__author__ = "Full Stack FastAPI Development Team"
__license__ = "MIT License"

__all__ = [
    # Core classes
    "MetricsRegistry", "AlertManager", "HealthChecker",
    "FastAPIMetricsMiddleware",

    # Enums
    "AlertSeverity", "HealthStatus",

    # Data classes
    "AlertRule", "Alert", "HealthCheck",

    # Convenience functions
    "increment_counter", "set_gauge", "record_histogram", "record_timer",
    "time_function", "start_monitoring", "stop_monitoring",
    "get_metrics_snapshot", "get_alerts_snapshot", "get_health_snapshot",
    "get_async_health_snapshot",

    # Registry access
    "get_registry", "get_alert_manager", "get_health_checker",

    # FastAPI dependencies
    "get_metrics_registry", "get_alert_manager_dep", "get_health_checker_dep",

    # Lifespan management
    "lifespan",

    # Configuration
    "FastAPIMetricsConfig", "FASTAPI_ALERT_RULES",
    "get_http_performance_alerts", "get_database_alerts",
    "get_security_alerts", "get_resource_alerts",
    "get_api_reliability_alerts", "get_scalability_alerts",
    "create_fastapi_alert_rule",

    # Health check helpers
    "create_database_health_check", "create_redis_health_check",
    "create_external_api_health_check"
]