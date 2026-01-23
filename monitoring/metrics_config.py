"""
Configuration Layer for Comprehensive Monitoring and Alerting System - FastAPI Edition

This module provides pre-configured alert rules, thresholds, and monitoring
settings specifically optimized for FastAPI applications.

Features:
- HTTP request/response monitoring rules
- Database performance and connection alerts
- API response time and error rate monitoring
- Authentication and security-related alerts
- Background task and queue monitoring
- Memory and CPU usage alerts
- Custom FastAPI-specific health checks

Author: Full Stack FastAPI Development Team
License: MIT License
"""

from typing import Dict, List, Any
import os
from .metrics import AlertRule, AlertSeverity, HealthStatus


class FastAPIMetricsConfig:
    """
    Configuration manager for FastAPI monitoring and alerting settings.

    Provides centralized configuration for:
    - HTTP request/response monitoring rules
    - Database performance and connection alerts
    - API response time and error rate thresholds
    - Authentication and security monitoring
    - Background task and queue alerts
    - System resource monitoring
    - FastAPI-specific health checks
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
        return os.path.join(os.path.dirname(__file__), "fastapi_monitoring_config.yaml")

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or use defaults."""
        # For now, return default configuration
        # In production, this would load from YAML/JSON
        return self._get_default_fastapi_config()

    def _get_default_fastapi_config(self) -> Dict[str, Any]:
        """Get default FastAPI monitoring configuration."""
        return {
            "alert_rules": self._get_fastapi_alert_rules(),
            "health_checks": self._get_fastapi_health_checks(),
            "performance_thresholds": self._get_fastapi_performance_thresholds(),
            "circuit_breakers": self._get_fastapi_circuit_breakers(),
            "monitoring_settings": self._get_fastapi_monitoring_settings()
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

    def _get_fastapi_alert_rules(self) -> List[AlertRule]:
        """Get default alert rules optimized for FastAPI applications."""
        return [
            # HTTP Response Time Alerts
            AlertRule(
                name="http_response_time_p95_high",
                description="HTTP response time P95 above 500ms",
                metric_name="http_request_duration_seconds",
                condition="value > 0.5",  # Check histogram p95
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "api", "type": "performance"}
            ),
            AlertRule(
                name="http_response_time_p99_critical",
                description="HTTP response time P99 above 2 seconds",
                metric_name="http_request_duration_seconds",
                condition="value > 2.0",  # Check histogram p99
                severity=AlertSeverity.ERROR,
                cooldown_seconds=180,
                labels={"component": "api", "type": "performance"}
            ),

            # HTTP Error Rate Alerts
            AlertRule(
                name="http_5xx_error_rate_high",
                description="HTTP 5xx error rate above 5%",
                metric_name="http_requests_5xx_rate",
                condition="value > 0.05",
                severity=AlertSeverity.ERROR,
                cooldown_seconds=180,
                labels={"component": "api", "type": "reliability"}
            ),
            AlertRule(
                name="http_4xx_error_rate_warning",
                description="HTTP 4xx error rate above 10%",
                metric_name="http_requests_4xx_rate",
                condition="value > 0.10",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "api", "type": "reliability"}
            ),

            # Database Connection Pool Alerts
            AlertRule(
                name="db_connection_pool_exhausted",
                description="Database connection pool 90% utilized",
                metric_name="db_connection_pool_usage",
                condition="value > 0.9",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "database", "type": "connectivity"}
            ),
            AlertRule(
                name="db_connection_pool_critical",
                description="Database connection pool 95% utilized",
                metric_name="db_connection_pool_usage",
                condition="value > 0.95",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=180,
                labels={"component": "database", "type": "connectivity"}
            ),

            # Database Query Performance
            AlertRule(
                name="db_query_duration_p95_high",
                description="Database query P95 duration above 200ms",
                metric_name="db_query_duration_seconds",
                condition="value > 0.2",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "database", "type": "performance"}
            ),

            # Authentication Failure Rate
            AlertRule(
                name="auth_failure_rate_high",
                description="Authentication failure rate above 20%",
                metric_name="auth_failure_rate",
                condition="value > 0.2",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "auth", "type": "security"}
            ),

            # Background Task Queue Backlog
            AlertRule(
                name="background_task_queue_backlog",
                description="Background task queue size above 100",
                metric_name="background_task_queue_size",
                condition="value > 100",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "background_tasks", "type": "performance"}
            ),

            # Memory Usage Alerts
            AlertRule(
                name="memory_usage_high",
                description="Memory usage above 80%",
                metric_name="system_memory_usage_percent",
                condition="value > 80.0",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "system", "type": "resources"}
            ),
            AlertRule(
                name="memory_usage_critical",
                description="Memory usage above 90%",
                metric_name="system_memory_usage_percent",
                condition="value > 90.0",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=180,
                labels={"component": "system", "type": "resources"}
            ),

            # Active Connections High
            AlertRule(
                name="active_connections_high",
                description="Active connections above 100",
                metric_name="active_connections",
                condition="value > 100",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "api", "type": "scalability"}
            ),

            # API Rate Limiting
            AlertRule(
                name="api_rate_limit_exceeded",
                description="API rate limit exceeded 50 times per minute",
                metric_name="api_rate_limit_exceeded_total",
                condition="value > 50",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=60,
                labels={"component": "api", "type": "scalability"}
            ),

            # External API Dependency Failures
            AlertRule(
                name="external_api_failure_rate",
                description="External API failure rate above 15%",
                metric_name="external_api_failure_rate",
                condition="value > 0.15",
                severity=AlertSeverity.ERROR,
                cooldown_seconds=300,
                labels={"component": "external_apis", "type": "reliability"}
            ),

            # Cache Hit Rate Degradation
            AlertRule(
                name="cache_hit_rate_low",
                description="Cache hit rate below 70%",
                metric_name="cache_hit_rate",
                condition="value < 0.7",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=600,
                labels={"component": "cache", "type": "performance"}
            ),

            # File Upload Size Issues
            AlertRule(
                name="file_upload_size_large",
                description="Large file uploads (>50MB) detected",
                metric_name="file_upload_size_bytes",
                condition="value > 52428800",  # 50MB in bytes
                severity=AlertSeverity.INFO,
                cooldown_seconds=3600,
                labels={"component": "uploads", "type": "monitoring"}
            ),

            # WebSocket Connection Issues
            AlertRule(
                name="websocket_connection_failures",
                description="WebSocket connection failures above 10 per minute",
                metric_name="websocket_connection_failures_total",
                condition="value > 10",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "websocket", "type": "connectivity"}
            ),

            # CPU Usage Alerts
            AlertRule(
                name="cpu_usage_high",
                description="CPU usage above 85%",
                metric_name="system_cpu_usage_percent",
                condition="value > 85.0",
                severity=AlertSeverity.WARNING,
                cooldown_seconds=300,
                labels={"component": "system", "type": "resources"}
            ),

            # Disk Space Alerts
            AlertRule(
                name="disk_space_low",
                description="Disk space below 10%",
                metric_name="system_disk_free_percent",
                condition="value < 10.0",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=1800,
                labels={"component": "system", "type": "resources"}
            ),

            # SSL/TLS Certificate Expiry
            AlertRule(
                name="ssl_certificate_expiry",
                description="SSL certificate expires within 30 days",
                metric_name="ssl_certificate_days_until_expiry",
                condition="value < 30",
                severity=AlertSeverity.CRITICAL,
                cooldown_seconds=86400,  # 24 hours
                labels={"component": "security", "type": "security"}
            )
        ]

    def _get_fastapi_health_checks(self) -> Dict[str, Dict[str, Any]]:
        """Get default health check configurations for FastAPI applications."""
        return {
            "database": {
                "endpoint": None,  # Database health check function
                "timeout": 5,
                "interval": 30,
                "weight": 1.0,
                "required_score": 0.9,
                "query": "SELECT 1",  # Simple health check query
                "connection_pool_check": True
            },
            "redis": {
                "endpoint": None,
                "timeout": 3,
                "interval": 30,
                "weight": 0.8,
                "required_score": 0.8,
                "ping_check": True
            },
            "external_apis": {
                "endpoint": None,
                "timeout": 10,
                "interval": 60,
                "weight": 0.6,
                "required_score": 0.7,
                "apis": [],  # List of external API endpoints to check
            },
            "file_system": {
                "endpoint": None,
                "timeout": 5,
                "interval": 300,
                "weight": 0.7,
                "required_score": 0.9,
                "min_free_space_gb": 5,
                "paths": ["/tmp", "/var/log", "/app"]
            },
            "background_tasks": {
                "endpoint": None,
                "timeout": 5,
                "interval": 30,
                "weight": 0.5,
                "required_score": 0.8,
                "max_queue_size": 1000,
                "max_processing_time": 300
            },
            "system_resources": {
                "endpoint": None,
                "timeout": 5,
                "interval": 60,
                "weight": 0.9,
                "required_score": 0.9,
                "max_memory_percent": 90,
                "max_cpu_percent": 85,
                "min_disk_free_percent": 10
            },
            "application": {
                "endpoint": "/health",
                "timeout": 10,
                "interval": 30,
                "weight": 1.0,
                "required_score": 0.95,
                "check_startup_time": True,
                "check_dependencies": True
            }
        }

    def _get_fastapi_performance_thresholds(self) -> Dict[str, Dict[str, Any]]:
        """Get default performance monitoring thresholds for FastAPI applications."""
        return {
            "http_response_time": {
                "p50_max": 100,  # milliseconds
                "p95_max": 500,
                "p99_max": 1000,
                "target_p50": 50
            },
            "database_query_time": {
                "p50_max": 20,   # milliseconds
                "p95_max": 100,
                "p99_max": 300,
                "target_p50": 10
            },
            "external_api_call_time": {
                "p50_max": 200,  # milliseconds
                "p95_max": 1000,
                "p99_max": 3000,
                "target_p50": 100
            },
            "file_upload_time": {
                "p50_max": 5000,  # milliseconds (5 seconds)
                "p95_max": 15000,
                "p99_max": 30000,
                "target_p50": 2000
            },
            "background_task_processing": {
                "p50_max": 60000,  # milliseconds (1 minute)
                "p95_max": 300000,  # 5 minutes
                "p99_max": 600000,  # 10 minutes
                "target_p50": 30000   # 30 seconds
            },
            "websocket_message_processing": {
                "p50_max": 10,   # milliseconds
                "p95_max": 50,
                "p99_max": 100,
                "target_p50": 5
            },
            "authentication_time": {
                "p50_max": 100,  # milliseconds
                "p95_max": 300,
                "p99_max": 500,
                "target_p50": 50
            }
        }

    def _get_fastapi_circuit_breakers(self) -> Dict[str, Dict[str, Any]]:
        """Get default circuit breaker configurations for FastAPI applications."""
        return {
            "database": {
                "failure_threshold": 5,
                "recovery_timeout": 30,
                "success_threshold": 3,
                "monitoring_window": 300,
                "expected_exception": Exception
            },
            "external_apis": {
                "failure_threshold": 3,
                "recovery_timeout": 60,
                "success_threshold": 2,
                "monitoring_window": 600,
                "expected_exception": Exception
            },
            "redis_cache": {
                "failure_threshold": 3,
                "recovery_timeout": 15,
                "success_threshold": 2,
                "monitoring_window": 180,
                "expected_exception": Exception
            },
            "file_operations": {
                "failure_threshold": 5,
                "recovery_timeout": 30,
                "success_threshold": 2,
                "monitoring_window": 300,
                "expected_exception": (OSError, IOError)
            },
            "email_service": {
                "failure_threshold": 3,
                "recovery_timeout": 120,
                "success_threshold": 2,
                "monitoring_window": 600,
                "expected_exception": Exception
            },
            "payment_gateway": {
                "failure_threshold": 2,
                "recovery_timeout": 300,
                "success_threshold": 2,
                "monitoring_window": 900,
                "expected_exception": Exception
            }
        }

    def _get_fastapi_monitoring_settings(self) -> Dict[str, Any]:
        """Get default monitoring system settings for FastAPI applications."""
        return {
            "metrics_history_limit": 10000,
            "alert_check_interval": 30,
            "health_check_interval": 60,
            "metrics_retention_days": 30,
            "alert_history_limit": 1000,
            "health_history_limit": 100,
            "enable_prometheus_export": True,
            "prometheus_port": 9090,
            "enable_detailed_logging": True,
            "alert_webhook_url": None,
            "notification_email": None,
            "slack_webhook_url": None,
            "enable_http_metrics": True,
            "enable_database_metrics": True,
            "enable_cache_metrics": True,
            "enable_background_task_metrics": True,
            "enable_authentication_metrics": True,
            "enable_file_upload_metrics": True,
            "enable_websocket_metrics": True,
            "metrics_endpoint_auth_required": False,
            "health_endpoint_auth_required": False,
            "alerts_endpoint_auth_required": True
        }


# Pre-configured alert rules for common FastAPI scenarios
FASTAPI_ALERT_RULES = FastAPIMetricsConfig().get_alert_rules()


def get_http_performance_alerts() -> List[AlertRule]:
    """Get HTTP performance monitoring alerts."""
    return [
        rule for rule in FASTAPI_ALERT_RULES
        if "http" in rule.name and "performance" in rule.labels.get("type", "")
    ]


def get_database_alerts() -> List[AlertRule]:
    """Get database monitoring alerts."""
    return [
        rule for rule in FASTAPI_ALERT_RULES
        if "db" in rule.name or "database" in rule.labels.get("component", "")
    ]


def get_security_alerts() -> List[AlertRule]:
    """Get security and authentication related alerts."""
    return [
        rule for rule in FASTAPI_ALERT_RULES
        if rule.labels.get("type") == "security" or "auth" in rule.name
    ]


def get_resource_alerts() -> List[AlertRule]:
    """Get system resource monitoring alerts."""
    return [
        rule for rule in FASTAPI_ALERT_RULES
        if rule.labels.get("type") == "resources" or "system" in rule.labels.get("component", "")
    ]


def get_api_reliability_alerts() -> List[AlertRule]:
    """Get API reliability and error rate alerts."""
    return [
        rule for rule in FASTAPI_ALERT_RULES
        if "reliability" in rule.labels.get("type", "") or "error" in rule.name
    ]


def get_scalability_alerts() -> List[AlertRule]:
    """Get scalability and performance alerts."""
    return [
        rule for rule in FASTAPI_ALERT_RULES
        if rule.labels.get("type") == "scalability" or "rate_limit" in rule.name
    ]


def create_fastapi_alert_rule(
    name: str,
    description: str,
    metric_name: str,
    condition: str,
    severity: AlertSeverity,
    cooldown_seconds: int = 300,
    component: str = "api",
    alert_type: str = "performance"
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
        labels={"component": component, "type": alert_type}
    )


# FastAPI-specific health check functions
def create_database_health_check(db_session_factory):
    """
    Create a database health check function.

    Args:
        db_session_factory: Function that returns a database session

    Returns:
        Health check function
    """
    def check():
        try:
            from .metrics import HealthStatus
            import time

            start_time = time.time()
            # Try to execute a simple query
            session = db_session_factory()
            session.execute("SELECT 1")
            session.close()

            response_time = time.time() - start_time

            return {
                "component": "database",
                "status": HealthStatus.HEALTHY.value,
                "score": 1.0,
                "message": "Database connection healthy",
                "timestamp": time.time(),
                "response_time": response_time,
                "details": {"connection_time": response_time}
            }
        except Exception as e:
            return {
                "component": "database",
                "status": HealthStatus.UNHEALTHY.value,
                "score": 0.0,
                "message": f"Database health check failed: {e}",
                "timestamp": time.time(),
                "details": {"error": str(e)}
            }

    return check


def create_redis_health_check(redis_client):
    """
    Create a Redis health check function.

    Args:
        redis_client: Redis client instance

    Returns:
        Health check function
    """
    def check():
        try:
            from .metrics import HealthStatus
            import time

            start_time = time.time()
            redis_client.ping()

            response_time = time.time() - start_time

            return {
                "component": "redis",
                "status": HealthStatus.HEALTHY.value,
                "score": 1.0,
                "message": "Redis connection healthy",
                "timestamp": time.time(),
                "response_time": response_time,
                "details": {"ping_time": response_time}
            }
        except Exception as e:
            return {
                "component": "redis",
                "status": HealthStatus.UNHEALTHY.value,
                "score": 0.0,
                "message": f"Redis health check failed: {e}",
                "timestamp": time.time(),
                "details": {"error": str(e)}
            }

    return check


def create_external_api_health_check(api_url: str, timeout: float = 5.0):
    """
    Create an external API health check function.

    Args:
        api_url: URL of the external API to check
        timeout: Request timeout in seconds

    Returns:
        Health check function
    """
    def check():
        try:
            from .metrics import HealthStatus
            import requests
            import time

            start_time = time.time()
            response = requests.get(api_url, timeout=timeout)

            response_time = time.time() - start_time

            if response.status_code == 200:
                return {
                    "component": f"external_api_{api_url}",
                    "status": HealthStatus.HEALTHY.value,
                    "score": 1.0,
                    "message": f"External API {api_url} is healthy",
                    "timestamp": time.time(),
                    "response_time": response_time,
                    "details": {"status_code": response.status_code, "response_time": response_time}
                }
            else:
                return {
                    "component": f"external_api_{api_url}",
                    "status": HealthStatus.DEGRADED.value,
                    "score": 0.5,
                    "message": f"External API {api_url} returned status {response.status_code}",
                    "timestamp": time.time(),
                    "response_time": response_time,
                    "details": {"status_code": response.status_code}
                }
        except Exception as e:
            return {
                "component": f"external_api_{api_url}",
                "status": HealthStatus.UNHEALTHY.value,
                "score": 0.0,
                "message": f"External API {api_url} health check failed: {e}",
                "timestamp": time.time(),
                "details": {"error": str(e)}
            }

    return check