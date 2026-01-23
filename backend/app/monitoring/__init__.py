"""
Comprehensive Monitoring and Alerting System for Full-Stack FastAPI

This package provides enterprise-grade observability features optimized for FastAPI applications:
- Async-compatible metrics collection with thread-safe operations
- FastAPI dependency injection integration
- SQLAlchemy database monitoring
- REST API performance tracking
- Configurable alerting with severity levels and cooldowns
- Multi-dimensional health assessment with scoring
- Circuit breaker infrastructure resilience
- Comprehensive error handling and structured logging

Main Components:
- AsyncMetricsRegistry: Core async metrics collection and storage
- AsyncAlertManager: Rule-based alerting system with async monitoring
- AsyncHealthChecker: Multi-dimensional health assessment
- AsyncCircuitBreaker: Infrastructure resilience with circuit breaker pattern
- FastAPIMetricsConfig: FastAPI-optimized alert rules and thresholds

Usage:
    from app.monitoring import (
        increment_counter, set_gauge, record_histogram, record_timer,
        record_http_request, record_db_query,
        start_monitoring, get_metrics_snapshot, get_health_snapshot
    )

    # Record metrics
    await increment_counter("api_requests_total", labels={"endpoint": "/api/v1/data"})
    await set_gauge("active_connections", 25)
    await record_histogram("request_duration", 0.234)
    await record_http_request("GET", "/api/users", 200, 0.150)

    # Start monitoring
    await start_monitoring()

    # Get snapshots
    metrics = await get_metrics_snapshot()
    health = await get_health_snapshot()

Author: Full-Stack FastAPI Development Team
License: MIT License
Version: 1.0.0
"""

from .circuit_breaker import (
    AsyncCircuitBreaker,
    CircuitBreakerOpenException,
    CircuitBreakerState,
    async_circuit_breaker,
    circuit_breaker_health_check,
    create_api_circuit_breaker,
    create_circuit_breaker,
    create_database_circuit_breaker,
    create_email_circuit_breaker,
    create_redis_circuit_breaker,
    database_circuit_context,
    get_all_circuit_breakers,
    get_circuit_breaker,
    protected_api_call,
    protected_database_operation,
    register_circuit_breaker,
)

from .config import (
    FASTAPI_ALERT_RULES,
    FastAPIMetricsConfig,
    create_database_health_check,
    create_fastapi_alert_rule,
    create_redis_health_check,
    get_api_alerts,
    get_database_alerts,
    get_performance_alerts,
    get_resource_alerts,
    get_security_alerts,
)

from .metrics import (
    Alert,
    AlertRule,
    AlertSeverity,
    AsyncAlertManager,
    AsyncHealthChecker,
    AsyncMetricsRegistry,
    HealthCheck,
    HealthStatus,
    get_alert_manager,
    get_alerts_snapshot,
    get_health_checker,
    get_health_snapshot,
    get_metrics_registry,
    get_metrics_snapshot,
    increment_counter,
    record_db_query,
    record_histogram,
    record_http_request,
    record_timer,
    set_gauge,
    start_monitoring,
    stop_monitoring,
    time_async_function,
)

__version__ = "1.0.0"
__author__ = "Full-Stack FastAPI Development Team"
__license__ = "MIT License"

__all__ = [
    # Core classes
    "AsyncMetricsRegistry",
    "AsyncAlertManager",
    "AsyncHealthChecker",
    "AsyncCircuitBreaker",
    "FastAPIMetricsConfig",
    # Enums
    "AlertSeverity",
    "HealthStatus",
    "CircuitBreakerState",
    # Data classes
    "AlertRule",
    "Alert",
    "HealthCheck",
    "CircuitBreakerOpenException",
    # Convenience functions
    "increment_counter",
    "set_gauge",
    "record_histogram",
    "record_timer",
    "record_http_request",
    "record_db_query",
    "time_async_function",
    "start_monitoring",
    "stop_monitoring",
    "get_metrics_snapshot",
    "get_alerts_snapshot",
    "get_health_snapshot",
    # Registry access
    "get_metrics_registry",
    "get_alert_manager",
    "get_health_checker",
    "get_circuit_breaker",
    "register_circuit_breaker",
    "get_all_circuit_breakers",
    # Circuit breaker helpers
    "async_circuit_breaker",
    "create_circuit_breaker",
    "create_database_circuit_breaker",
    "create_api_circuit_breaker",
    "create_redis_circuit_breaker",
    "create_email_circuit_breaker",
    "database_circuit_context",
    "protected_database_operation",
    "protected_api_call",
    "circuit_breaker_health_check",
    # Predefined configurations
    "FASTAPI_ALERT_RULES",
    "get_api_alerts",
    "get_database_alerts",
    "get_security_alerts",
    "get_performance_alerts",
    "get_resource_alerts",
    "create_fastapi_alert_rule",
    "create_database_health_check",
    "create_redis_health_check",
]
