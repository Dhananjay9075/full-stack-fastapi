"""
Configuration Layer for FastAPI Monitoring and Alerting System

This module provides FastAPI-optimized alert rules, thresholds, and monitoring
settings for enterprise-grade observability in full-stack applications.

Features:
- FastAPI-specific alert rules (HTTP, database, background tasks)
- Async-compatible health check configurations
- API endpoint monitoring thresholds
- Database performance monitoring
- Background task health checks

Author: Full-Stack FastAPI Development Team
License: MIT License
"""

from typing import Dict, List, Any
import os
from .metrics import AlertRule, AlertSeverity, HealthCheck, HealthStatus


class FastAPIMetricsConfig:
    """
    Configuration manager for FastAPI monitoring and alerting settings.

    Provides FastAPI-optimized configuration for:
    - HTTP API monitoring and alerting
    - Database query performance tracking
    - Background task health monitoring
    - Authentication and authorization metrics
    - File upload/download monitoring
    """

    def __init__(self, config_file: str = None):
        """
        Initialize FastAPI metrics configuration.

        Args:
            config_file: Optional path to custom configuration file
        """
        self.config_file = config_file or self._get_default_config_path()
        self._config = self._load_config()

    def _get_default_config_path(self) -> str:
        """Get default configuration file path."""
        return os.path.join(os.path.dirname(__file__), "monitoring_config.yaml")

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or use defaults."""
        # For now, return default configuration
        # In production, this would load from YAML/JSON
        return self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default FastAPI monitoring configuration."""
        return {
            "alert_rules": self._get_default_alert_rules(),
            "health_checks": self._get_default_health_checks(),
            "performance_thresholds": self._get_default_performance_thresholds(),
            "circuit_breakers": self._get_default_circuit_breakers(),
            "monitoring_settings": self._get_default_monitoring_settings(),
        }

    def get_alert_rules(self) -> List[AlertRule]:
        """Get all configured alert rules."""
        return self._config["alert_rules"]

    def get_health_check_config(self, component: str) -> Dict[str, Any]:
        """Get health check configuration for a component."""
        return self._config["health_checks"].get(component, {})

    def get_performance_thresholds(self, component: str) -> Dict[str, Any]:
        """Get performance thresholds for a component."""
        return self._config["performance_thresholds"].get(component, {})

    def get_circuit_breaker_config(self, component: str) -> Dict[str, Any]:
        """Get circuit breaker configuration for a component."""
        return self._config["circuit_breakers"].get(component, {})

    def get_monitoring_settings(self) -> Dict[str, Any]:
        """Get general monitoring settings."""
        return self._config["monitoring_settings"]

    def _get_default_alert_rules(self) -> List[AlertRule]:
        """Get default alert rules optimized for FastAPI applications."""
        return [
            # HTTP API Success Rate Monitoring
            AlertRule(
                name="api_success_rate_low",
                description="API success rate below 95%",
                metric_name="http_responses_2xx",
                condition="value < 95",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "api", "type": "availability"},
            ),
            AlertRule(
                name="api_success_rate_critical",
                description="API success rate below 80%",
                metric_name="http_responses_2xx",
                condition="value < 80",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=180,
                labels={"component": "api", "type": "availability"},
            ),
            # HTTP Error Rate Monitoring
            AlertRule(
                name="api_error_rate_high",
                description="API 4xx error rate above 10%",
                metric_name="http_responses_4xx",
                condition="value > 10",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "api", "type": "reliability"},
            ),
            AlertRule(
                name="api_5xx_error_rate",
                description="API 5xx error rate above 5%",
                metric_name="http_responses_5xx",
                condition="value > 5",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=180,
                labels={"component": "api", "type": "reliability"},
            ),
            # API Response Time Monitoring
            AlertRule(
                name="api_response_time_high",
                description="API response time p95 above 2 seconds",
                metric_name="http_request_duration",
                condition="value > 2.0",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "api", "type": "performance"},
            ),
            AlertRule(
                name="api_response_time_critical",
                description="API response time p95 above 5 seconds",
                metric_name="http_request_duration",
                condition="value > 5.0",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=180,
                labels={"component": "api", "type": "performance"},
            ),
            # Database Query Performance
            AlertRule(
                name="db_query_time_high",
                description="Database query time p95 above 1 second",
                metric_name="db_query_duration",
                condition="value > 1.0",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "database", "type": "performance"},
            ),
            AlertRule(
                name="db_query_time_critical",
                description="Database query time p95 above 3 seconds",
                metric_name="db_query_duration",
                condition="value > 3.0",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=180,
                labels={"component": "database", "type": "performance"},
            ),
            # Database Connection Pool
            AlertRule(
                name="db_connection_pool_exhausted",
                description="Database connection pool usage above 90%",
                metric_name="db_connection_pool_usage",
                condition="value > 90",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "database", "type": "resources"},
            ),
            AlertRule(
                name="db_connection_pool_critical",
                description="Database connection pool exhausted",
                metric_name="db_connection_pool_usage",
                condition="value >= 100",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=60,
                labels={"component": "database", "type": "resources"},
            ),
            # Authentication Failures
            AlertRule(
                name="auth_failure_rate_high",
                description="Authentication failure rate above 20%",
                metric_name="auth_failures_total",
                condition="value > 20",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=600,
                labels={"component": "auth", "type": "security"},
            ),
            AlertRule(
                name="auth_brute_force_attempt",
                description="Potential brute force attack detected",
                metric_name="auth_failures_per_minute",
                condition="value > 10",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=300,
                labels={"component": "auth", "type": "security"},
            ),
            # File Upload Monitoring
            AlertRule(
                name="file_upload_size_large",
                description="Large file uploads detected (>100MB)",
                metric_name="file_upload_size_bytes",
                condition="value > 104857600",  # 100MB
                severity=AlertSeverity.WARNING,
                cooldown_seconds=3600,
                labels={"component": "files", "type": "performance"},
            ),
            # Background Task Monitoring
            AlertRule(
                name="background_task_queue_backlog",
                description="Background task queue has significant backlog",
                metric_name="background_task_queue_size",
                condition="value > 1000",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "background_tasks", "type": "performance"},
            ),
            AlertRule(
                name="background_task_failures",
                description="Background task failure rate above 10%",
                metric_name="background_task_failures",
                condition="value > 10",
                severity=AlertSeverity.ERROR,
                cooldown_seconds=600,
                labels={"component": "background_tasks", "type": "reliability"},
            ),
            # Memory Usage Monitoring
            AlertRule(
                name="memory_usage_high",
                description="Application memory usage above 80%",
                metric_name="memory_usage_percent",
                condition="value > 80",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "system", "type": "resources"},
            ),
            AlertRule(
                name="memory_usage_critical",
                description="Application memory usage above 95%",
                metric_name="memory_usage_percent",
                condition="value > 95",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=180,
                labels={"component": "system", "type": "resources"},
            ),
            # CPU Usage Monitoring
            AlertRule(
                name="cpu_usage_high",
                description="Application CPU usage above 70%",
                metric_name="cpu_usage_percent",
                condition="value > 70",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "system", "type": "resources"},
            ),
        ]

    def _get_default_health_checks(self) -> Dict[str, Dict[str, Any]]:
        """Get default health check configurations for FastAPI."""
        return {
            "fastapi_app": {
                "endpoint": "/health",
                "timeout": 30,
                "interval": 60,
                "weight": 1.0,
                "required_score": 0.9,
            },
            "database": {
                "connection_timeout": 10,
                "query_timeout": 30,
                "pool_check": True,
                "weight": 1.0,
                "required_score": 0.95,
            },
            "redis_cache": {
                "connection_timeout": 5,
                "ping_interval": 30,
                "weight": 0.8,
                "required_score": 0.9,
            },
            "external_apis": {
                "timeout": 10,
                "services": ["email_service", "notification_service"],
                "weight": 0.7,
                "required_score": 0.8,
            },
            "background_tasks": {
                "queue_max_size": 1000,
                "failure_threshold": 0.1,
                "weight": 0.6,
                "required_score": 0.8,
            },
            "file_system": {
                "min_free_space_gb": 5,
                "max_file_age_days": 30,
                "weight": 0.5,
                "required_score": 0.9,
            },
        }

    def _get_default_performance_thresholds(self) -> Dict[str, Dict[str, Any]]:
        """Get default performance thresholds for FastAPI."""
        return {
            "http_response_time": {
                "p50_max": 200,  # milliseconds
                "p95_max": 500,
                "p99_max": 1000,
                "endpoint_specific": {
                    "/api/auth": {"p95_max": 300},
                    "/api/users": {"p95_max": 400},
                    "/api/items": {"p95_max": 600},
                },
            },
            "database_query_time": {
                "p50_max": 50,  # milliseconds
                "p95_max": 200,
                "p99_max": 500,
                "operation_specific": {
                    "SELECT": {"p95_max": 150},
                    "INSERT": {"p95_max": 100},
                    "UPDATE": {"p95_max": 200},
                    "DELETE": {"p95_max": 100},
                },
            },
            "redis_operation_time": {
                "p50_max": 10,  # milliseconds
                "p95_max": 50,
                "p99_max": 100,
            },
            "background_task_duration": {
                "p50_max": 300,  # seconds (5 minutes)
                "p95_max": 1800,  # seconds (30 minutes)
                "p99_max": 3600,  # seconds (1 hour)
            },
            "file_operation_time": {
                "upload_p95_max": 30000,  # milliseconds (30 seconds)
                "download_p95_max": 10000,  # milliseconds (10 seconds)
            },
        }

    def _get_default_circuit_breakers(self) -> Dict[str, Dict[str, Any]]:
        """Get default circuit breaker configurations for FastAPI."""
        return {
            "database": {
                "failure_threshold": 5,
                "recovery_timeout": 30,
                "success_threshold": 3,
                "monitoring_window": 300,
                "expected_exceptions": ["OperationalError", "ConnectionError"],
            },
            "external_apis": {
                "failure_threshold": 3,
                "recovery_timeout": 60,
                "success_threshold": 2,
                "monitoring_window": 600,
                "expected_exceptions": ["HTTPError", "ConnectionError", "Timeout"],
            },
            "redis_cache": {
                "failure_threshold": 3,
                "recovery_timeout": 15,
                "success_threshold": 2,
                "monitoring_window": 180,
                "expected_exceptions": ["ConnectionError", "TimeoutError"],
            },
            "email_service": {
                "failure_threshold": 5,
                "recovery_timeout": 120,
                "success_threshold": 2,
                "monitoring_window": 900,
                "expected_exceptions": ["SMTPError", "ConnectionError"],
            },
            "file_operations": {
                "failure_threshold": 3,
                "recovery_timeout": 45,
                "success_threshold": 2,
                "monitoring_window": 300,
                "expected_exceptions": ["OSError", "PermissionError"],
            },
        }

    def _get_default_monitoring_settings(self) -> Dict[str, Any]:
        """Get default monitoring system settings for FastAPI."""
        return {
            "metrics_history_limit": 10000,
            "alert_check_interval": 30,
            "health_check_interval": 60,
            "metrics_retention_days": 30,
            "alert_history_limit": 1000,
            "health_history_limit": 100,
            "enable_prometheus_export": False,
            "prometheus_port": 9090,
            "enable_detailed_logging": True,
            "alert_webhook_url": None,
            "notification_email": None,
            "slack_webhook_url": None,
            # FastAPI-specific settings
            "track_request_headers": False,
            "track_request_body_size": True,
            "track_db_connection_pool": True,
            "track_background_tasks": True,
            "track_authentication_events": True,
            "track_file_operations": True,
            "enable_request_tracing": False,
            "trace_sampling_rate": 0.1,
        }


# Pre-configured alert rules for common FastAPI scenarios
FASTAPI_ALERT_RULES = FastAPIMetricsConfig().get_alert_rules()


def get_api_alerts() -> List[AlertRule]:
    """Get HTTP API monitoring alerts."""
    return [
        rule for rule in FASTAPI_ALERT_RULES if rule.labels.get("component") == "api"
    ]


def get_database_alerts() -> List[AlertRule]:
    """Get database monitoring alerts."""
    return [
        rule
        for rule in FASTAPI_ALERT_RULES
        if rule.labels.get("component") == "database"
    ]


def get_security_alerts() -> List[AlertRule]:
    """Get security monitoring alerts."""
    return [
        rule
        for rule in FASTAPI_ALERT_RULES
        if rule.labels.get("component") == "auth"
        or rule.labels.get("type") == "security"
    ]


def get_performance_alerts() -> List[AlertRule]:
    """Get performance monitoring alerts."""
    return [
        rule for rule in FASTAPI_ALERT_RULES if rule.labels.get("type") == "performance"
    ]


def get_resource_alerts() -> List[AlertRule]:
    """Get resource monitoring alerts (CPU, memory)."""
    return [
        rule for rule in FASTAPI_ALERT_RULES if rule.labels.get("type") == "resources"
    ]


def create_fastapi_alert_rule(
    name: str,
    description: str,
    metric_name: str,
    condition: str,
    severity: AlertSeverity,
    cooldown_seconds: int = 300,
    component: str = "fastapi",
    alert_type: str = "custom",
) -> AlertRule:
    """
    Create a custom alert rule optimized for FastAPI applications.

    Args:
        name: Unique rule name
        description: Human-readable description
        metric_name: Name of metric to monitor
        condition: Condition expression (e.g., "value > 80")
        severity: Alert severity level
        cooldown_seconds: Minimum time between alerts
        component: Component name for labeling
        alert_type: Alert type for categorization

    Returns:
        Configured AlertRule instance
    """
    return AlertRule(
        name=name,
        description=description,
        metric_name=metric_name,
        condition=condition,
        severity=severity,
        cooldown_seconds=cooldown_seconds,
        enabled=True,
        labels={"component": component, "type": alert_type},
    )


# FastAPI-specific health check functions
async def create_database_health_check(db_session) -> HealthCheck:
    """Create a database health check for FastAPI."""
    import time

    start_time = time.time()
    try:
        # Simple query to test database connectivity
        await db_session.execute("SELECT 1")
        duration = time.time() - start_time

        return HealthCheck(
            component="database",
            status=HealthStatus.HEALTHY,
            score=1.0,
            message="Database connection healthy",
            timestamp=time.time(),
            details={
                "connection_time": duration,
                "status": "connected",
            },
        )
    except Exception as e:
        duration = time.time() - start_time
        return HealthCheck(
            component="database",
            status=HealthStatus.UNHEALTHY,
            score=0.0,
            message=f"Database connection failed: {str(e)}",
            timestamp=time.time(),
            details={
                "connection_time": duration,
                "error": str(e),
            },
        )


async def create_redis_health_check(redis_client) -> HealthCheck:
    """Create a Redis health check for FastAPI."""
    import time

    start_time = time.time()
    try:
        # Ping Redis to test connectivity
        await redis_client.ping()
        duration = time.time() - start_time

        return HealthCheck(
            component="redis_cache",
            status=HealthStatus.HEALTHY,
            score=1.0,
            message="Redis connection healthy",
            timestamp=time.time(),
            details={
                "ping_time": duration,
                "status": "connected",
            },
        )
    except Exception as e:
        duration = time.time() - start_time
        return HealthCheck(
            component="redis_cache",
            status=HealthStatus.UNHEALTHY,
            score=0.0,
            message=f"Redis connection failed: {str(e)}",
            timestamp=time.time(),
            details={
                "ping_time": duration,
                "error": str(e),
            },
        )
