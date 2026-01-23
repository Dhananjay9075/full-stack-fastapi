"""
Comprehensive Metrics, Alerting, and Health Monitoring System for Full Stack FastAPI

This module provides enterprise-grade observability features for FastAPI applications:
- Thread-safe metrics collection (counters, gauges, histograms, timers)
- Rule-based alerting with configurable severity levels and cooldowns
- Multi-dimensional health assessment with scoring
- FastAPI-specific middleware and dependency injection
- Comprehensive error handling and logging
- RESTful monitoring endpoints integration

Author: Full Stack FastAPI Development Team
License: MIT License
"""

import asyncio
import threading
import time
import logging
from typing import Dict, List, Optional, Callable, Any, Union, AsyncContextManager, Awaitable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from enum import Enum
from collections import deque
import json
import statistics

from fastapi import Request, Response, Depends, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Alert severity levels with corresponding priorities."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class HealthStatus(Enum):
    """Health status levels for components and overall system."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class MetricValue:
    """Represents a single metric measurement with timestamp."""

    name: str
    value: Union[int, float]
    timestamp: float
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class AlertRule:
    """Configuration for an alert rule with thresholds and actions."""

    name: str
    description: str
    metric_name: str
    condition: str  # e.g., "value > 80", "value < 0.5"
    severity: AlertSeverity
    cooldown_seconds: int = 300
    enabled: bool = True
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class Alert:
    """Active or resolved alert instance."""

    rule_name: str
    severity: AlertSeverity
    message: str
    timestamp: float
    resolved: bool = False
    resolved_timestamp: Optional[float] = None
    value: Optional[Union[int, float]] = None
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class HealthCheck:
    """Result of a health check for a component."""

    component: str
    status: HealthStatus
    score: float  # 0.0 to 1.0, where 1.0 is perfectly healthy
    message: str
    timestamp: float
    details: Dict[str, Any] = field(default_factory=dict)
    response_time: Optional[float] = None


class MetricsRegistry:
    """
    Thread-safe metrics registry with bounded history storage for FastAPI applications.

    Provides centralized collection and storage of various metric types optimized for
    web applications:
    - Counters: monotonically increasing values (API requests, errors)
    - Gauges: values that can increase or decrease (active connections, memory usage)
    - Histograms: statistical distribution of values (response times, payload sizes)
    - Timers: duration measurements (database queries, external API calls)

    Features:
    - Thread-safe operations using locks
    - Configurable history limits to prevent memory leaks
    - Efficient storage with bounded deques
    - Statistical aggregations and percentiles
    - FastAPI request/response metrics integration
    """

    def __init__(self, max_history: int = 10000):
        """
        Initialize the metrics registry.

        Args:
            max_history: Maximum number of metric values to store per metric
        """
        self._lock = threading.RLock()
        self._max_history = max_history
        self._counters: Dict[str, int] = {}
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, deque] = {}
        self._timers: Dict[str, deque] = {}
        self._raw_metrics: Dict[str, deque] = {}

        # Metadata for metric types
        self._metric_types: Dict[str, str] = {}

        # FastAPI-specific metrics
        self._http_requests_total = 0
        self._http_requests_duration = deque(maxlen=max_history)
        self._http_requests_by_status: Dict[int, int] = {}
        self._active_connections = 0

        logger.info(f"Initialized MetricsRegistry with max_history={max_history}")

    def counter(
        self, name: str, value: int = 1, labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        Increment a counter metric.

        Args:
            name: Metric name
            value: Value to increment by (default: 1)
            labels: Optional labels for metric categorization
        """
        with self._lock:
            if name not in self._counters:
                self._counters[name] = 0
                self._metric_types[name] = "counter"

            self._counters[name] += value

            # Store raw metric for history
            self._store_raw_metric(name, self._counters[name], labels or {})

            logger.debug(f"Counter {name} incremented by {value}, new value: {self._counters[name]}")

    def gauge(
        self, name: str, value: float, labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        Set a gauge metric value.

        Args:
            name: Metric name
            value: Gauge value to set
            labels: Optional labels for metric categorization
        """
        with self._lock:
            self._gauges[name] = value
            self._metric_types[name] = "gauge"
            self._store_raw_metric(name, value, labels or {})

            logger.debug(f"Gauge {name} set to {value}")

    def histogram(
        self, name: str, value: float, labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        Add a value to a histogram metric.

        Args:
            name: Metric name
            value: Value to add to histogram
            labels: Optional labels for metric categorization
        """
        with self._lock:
            if name not in self._histograms:
                self._histograms[name] = deque(maxlen=self._max_history)
                self._metric_types[name] = "histogram"

            self._histograms[name].append(value)
            self._store_raw_metric(name, value, labels or {})

            logger.debug(f"Histogram {name} added value {value}")

    def timer(
        self, name: str, duration: float, labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        Record a timer/duration metric.

        Args:
            name: Metric name
            duration: Duration in seconds
            labels: Optional labels for metric categorization
        """
        with self._lock:
            if name not in self._timers:
                self._timers[name] = deque(maxlen=self._max_history)
                self._metric_types[name] = "timer"

            self._timers[name].append(duration)
            self._store_raw_metric(name, duration, labels or {})

            logger.debug(f"Timer {name} recorded duration {duration}")

    def _store_raw_metric(
        self, name: str, value: Union[int, float], labels: Dict[str, str]
    ) -> None:
        """Store raw metric value with timestamp for historical analysis."""
        if name not in self._raw_metrics:
            self._raw_metrics[name] = deque(maxlen=self._max_history)

        metric_value = MetricValue(
            name=name, value=value, timestamp=time.time(), labels=labels
        )

        self._raw_metrics[name].append(metric_value)

    def get_counter(self, name: str) -> int:
        """Get current counter value."""
        with self._lock:
            return self._counters.get(name, 0)

    def get_gauge(self, name: str) -> float:
        """Get current gauge value."""
        with self._lock:
            return self._gauges.get(name, 0.0)

    def get_histogram_stats(self, name: str) -> Optional[Dict[str, float]]:
        """Get statistical summary of histogram values."""
        with self._lock:
            if name not in self._histograms or not self._histograms[name]:
                return None

            values = list(self._histograms[name])
            return {
                "count": len(values),
                "mean": statistics.mean(values),
                "median": statistics.median(values),
                "min": min(values),
                "max": max(values),
                "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
                "p95": statistics.quantiles(values, n=20)[18]
                if len(values) >= 20
                else max(values),
                "p99": statistics.quantiles(values, n=100)[98]
                if len(values) >= 100
                else max(values),
            }

    def get_timer_stats(self, name: str) -> Optional[Dict[str, float]]:
        """Get statistical summary of timer values."""
        with self._lock:
            if name not in self._timers or not self._timers[name]:
                return None

            values = list(self._timers[name])
            return {
                "count": len(values),
                "mean": statistics.mean(values),
                "median": statistics.median(values),
                "min": min(values),
                "max": max(values),
                "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
                "p95": statistics.quantiles(values, n=20)[18]
                if len(values) >= 20
                else max(values),
                "p99": statistics.quantiles(values, n=100)[98]
                if len(values) >= 100
                else max(values),
            }

    def record_http_request(
        self, method: str, endpoint: str, status_code: int, duration: float
    ) -> None:
        """Record HTTP request metrics."""
        with self._lock:
            # Increment total requests
            self._http_requests_total += 1

            # Record by status code
            if status_code not in self._http_requests_by_status:
                self._http_requests_by_status[status_code] = 0
            self._http_requests_by_status[status_code] += 1

            # Record request duration
            self._http_requests_duration.append(duration)

            # Update general metrics
            self.counter(
                "http_requests_total",
                labels={"method": method, "endpoint": endpoint, "status": str(status_code)}
            )
            self.histogram("http_request_duration_seconds", duration, {"method": method, "endpoint": endpoint})

            logger.debug(f"Recorded HTTP request: {method} {endpoint} {status_code} in {duration:.3f}s")

    def increment_active_connections(self) -> None:
        """Increment active connections counter."""
        with self._lock:
            self._active_connections += 1
            self.gauge("active_connections", self._active_connections)

    def decrement_active_connections(self) -> None:
        """Decrement active connections counter."""
        with self._lock:
            self._active_connections = max(0, self._active_connections - 1)
            self.gauge("active_connections", self._active_connections)

    def get_http_metrics(self) -> Dict[str, Any]:
        """Get comprehensive HTTP metrics."""
        with self._lock:
            duration_stats = None
            if self._http_requests_duration:
                durations = list(self._http_requests_duration)
                duration_stats = {
                    "count": len(durations),
                    "mean": statistics.mean(durations),
                    "median": statistics.median(durations),
                    "p95": statistics.quantiles(durations, n=20)[18] if len(durations) >= 20 else max(durations),
                    "p99": statistics.quantiles(durations, n=100)[98] if len(durations) >= 100 else max(durations),
                }

            return {
                "total_requests": self._http_requests_total,
                "requests_by_status": dict(self._http_requests_by_status),
                "active_connections": self._active_connections,
                "duration_stats": duration_stats,
                "timestamp": time.time(),
            }

    def get_all_metrics(self) -> Dict[str, Any]:
        """Get comprehensive snapshot of all metrics."""
        with self._lock:
            result = {
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "histograms": {},
                "timers": {},
                "http": self.get_http_metrics(),
                "timestamp": time.time(),
            }

            # Add histogram statistics
            for name in self._histograms:
                stats = self.get_histogram_stats(name)
                if stats:
                    result["histograms"][name] = stats

            # Add timer statistics
            for name in self._timers:
                stats = self.get_timer_stats(name)
                if stats:
                    result["timers"][name] = stats

            return result

    def clear_all(self) -> None:
        """Clear all metrics (useful for testing)."""
        with self._lock:
            self._counters.clear()
            self._gauges.clear()
            self._histograms.clear()
            self._timers.clear()
            self._raw_metrics.clear()
            self._metric_types.clear()
            self._http_requests_total = 0
            self._http_requests_duration.clear()
            self._http_requests_by_status.clear()
            self._active_connections = 0
            logger.info("All metrics cleared")


class AlertManager:
    """
    Rule-based alerting system with cooldown prevention and severity management for FastAPI.

    Features:
    - Configurable alert rules with thresholds
    - Automatic cooldown prevention to avoid alert storms
    - Severity-based prioritization
    - Alert lifecycle management (active/resolved)
    - Integration with metrics registry
    - Async support for FastAPI applications
    """

    def __init__(self, metrics_registry: MetricsRegistry):
        """
        Initialize the alert manager.

        Args:
            metrics_registry: Metrics registry to monitor
        """
        self._lock = threading.RLock()
        self._metrics = metrics_registry
        self._rules: Dict[str, AlertRule] = {}
        self._active_alerts: Dict[str, Alert] = {}
        self._alert_history: deque = deque(maxlen=1000)

        # Background monitoring
        self._monitoring_thread: Optional[threading.Thread] = None
        self._stop_monitoring = threading.Event()
        self._check_interval = 30  # seconds

        logger.info("Initialized AlertManager")

    def add_rule(self, rule: AlertRule) -> None:
        """
        Add an alert rule to the monitoring system.

        Args:
            rule: Alert rule configuration
        """
        with self._lock:
            self._rules[rule.name] = rule
            logger.info(f"Added alert rule: {rule.name}")

    def remove_rule(self, rule_name: str) -> None:
        """
        Remove an alert rule.

        Args:
            rule_name: Name of the rule to remove
        """
        with self._lock:
            if rule_name in self._rules:
                del self._rules[rule_name]
                logger.info(f"Removed alert rule: {rule_name}")

    def start_monitoring(self) -> None:
        """Start the background monitoring thread."""
        if self._monitoring_thread and self._monitoring_thread.is_alive():
            logger.warning("Alert monitoring already running")
            return

        self._stop_monitoring.clear()
        self._monitoring_thread = threading.Thread(
            target=self._monitoring_loop, name="AlertMonitor", daemon=True
        )
        self._monitoring_thread.start()
        logger.info("Started alert monitoring")

    def stop_monitoring(self) -> None:
        """Stop the background monitoring thread."""
        if self._monitoring_thread:
            self._stop_monitoring.set()
            self._monitoring_thread.join(timeout=5.0)
            logger.info("Stopped alert monitoring")

    def _monitoring_loop(self) -> None:
        """Background monitoring loop that checks all rules periodically."""
        while not self._stop_monitoring.is_set():
            try:
                self._check_all_rules()
            except Exception as e:
                logger.error(f"Error in alert monitoring loop: {e}")

            self._stop_monitoring.wait(self._check_interval)

    def _check_all_rules(self) -> None:
        """Check all enabled alert rules against current metrics."""
        with self._lock:
            for rule in self._rules.values():
                if rule.enabled:
                    self._check_rule(rule)

    def _check_rule(self, rule: AlertRule) -> None:
        """Check a single alert rule and trigger alerts if needed."""
        try:
            # Get current metric value
            value = self._get_metric_value(rule.metric_name)
            if value is None:
                return

            # Evaluate condition
            if self._evaluate_condition(rule.condition, value):
                self._trigger_alert(rule, value)
            else:
                self._resolve_alert_if_exists(rule.name)

        except Exception as e:
            logger.error(f"Error checking rule {rule.name}: {e}")

    def _get_metric_value(self, metric_name: str) -> Optional[Union[int, float]]:
        """Get current value for a metric."""
        # Check different metric types
        if metric_name in self._metrics._counters:
            return self._metrics.get_counter(metric_name)
        elif metric_name in self._metrics._gauges:
            return self._metrics.get_gauge(metric_name)
        else:
            # For histograms/timers, return the most recent value
            if metric_name in self._metrics._raw_metrics:
                raw_values = self._metrics._raw_metrics[metric_name]
                if raw_values:
                    return raw_values[-1].value
        return None

    def _evaluate_condition(self, condition: str, value: Union[int, float]) -> bool:
        """Evaluate a condition string against a metric value."""
        try:
            # Simple condition evaluation (e.g., "value > 80", "value < 0.5")
            condition = condition.replace("value", str(value))
            return eval(condition, {"__builtins__": {}}, {})
        except Exception as e:
            logger.error(f"Error evaluating condition '{condition}': {e}")
            return False

    def _trigger_alert(self, rule: AlertRule, value: Union[int, float]) -> None:
        """Trigger an alert for a rule if cooldown allows."""
        alert_key = rule.name

        # Check if alert is already active and within cooldown
        if alert_key in self._active_alerts:
            existing_alert = self._active_alerts[alert_key]
            time_since_trigger = time.time() - existing_alert.timestamp

            if time_since_trigger < rule.cooldown_seconds:
                # Still in cooldown period
                return

        # Create new alert
        alert = Alert(
            rule_name=rule.name,
            severity=rule.severity,
            message=f"{rule.description} (value: {value})",
            timestamp=time.time(),
            value=value,
            labels=rule.labels.copy(),
        )

        self._active_alerts[alert_key] = alert
        self._alert_history.append(alert)

        logger.warning(
            f"Alert triggered: {alert.message} (severity: {alert.severity.value})"
        )

    def _resolve_alert_if_exists(self, rule_name: str) -> None:
        """Resolve an active alert if the condition is no longer met."""
        if rule_name in self._active_alerts:
            alert = self._active_alerts[rule_name]
            alert.resolved = True
            alert.resolved_timestamp = time.time()

            del self._active_alerts[rule_name]

            logger.info(f"Alert resolved: {rule_name}")

    def get_active_alerts(self) -> List[Alert]:
        """Get list of currently active alerts."""
        with self._lock:
            return list(self._active_alerts.values())

    def get_alert_history(self, limit: int = 100) -> List[Alert]:
        """Get recent alert history."""
        with self._lock:
            return list(self._alert_history)[-limit:]

    def get_alert_stats(self) -> Dict[str, Any]:
        """Get alert statistics."""
        with self._lock:
            active_by_severity = {}
            for alert in self._active_alerts.values():
                severity = alert.severity.value
                active_by_severity[severity] = active_by_severity.get(severity, 0) + 1

            return {
                "active_alerts": len(self._active_alerts),
                "active_by_severity": active_by_severity,
                "total_alerts_history": len(self._alert_history),
                "timestamp": time.time(),
            }


class HealthChecker:
    """
    Multi-dimensional health assessment system with scoring for FastAPI applications.

    Provides comprehensive health monitoring across different system components
    optimized for web applications:
    - Database connectivity and performance
    - External API dependencies
    - System resources (memory, CPU)
    - Application-specific health checks
    - Async health check support

    Features:
    - Configurable health checks with custom logic
    - Weighted scoring system for overall health
    - Historical health tracking
    - Component-level and system-level health assessment
    - FastAPI integration with dependency injection
    """

    def __init__(self, metrics_registry: MetricsRegistry):
        """
        Initialize the health checker.

        Args:
            metrics_registry: Metrics registry for health data
        """
        self._lock = threading.RLock()
        self._metrics = metrics_registry
        self._checks: Dict[str, Callable[[], HealthCheck]] = {}
        self._async_checks: Dict[str, Callable[[], Awaitable[HealthCheck]]] = {}
        self._health_history: deque = deque(maxlen=100)
        self._component_weights: Dict[str, float] = {}

        logger.info("Initialized HealthChecker")

    def add_check(
        self, component: str, check_func: Callable[[], HealthCheck], weight: float = 1.0
    ) -> None:
        """
        Add a synchronous health check for a component.

        Args:
            component: Component name
            check_func: Function that performs the health check
            weight: Weight for this component in overall health scoring (0.0-1.0)
        """
        with self._lock:
            self._checks[component] = check_func
            self._component_weights[component] = weight
            logger.info(f"Added health check for component: {component}")

    def add_async_check(
        self, component: str, check_func: Callable[[], Awaitable[HealthCheck]], weight: float = 1.0
    ) -> None:
        """
        Add an asynchronous health check for a component.

        Args:
            component: Component name
            check_func: Async function that performs the health check
            weight: Weight for this component in overall health scoring (0.0-1.0)
        """
        with self._lock:
            self._async_checks[component] = check_func
            self._component_weights[component] = weight
            logger.info(f"Added async health check for component: {component}")

    def remove_check(self, component: str) -> None:
        """
        Remove a health check for a component.

        Args:
            component: Component name to remove
        """
        with self._lock:
            if component in self._checks:
                del self._checks[component]
            if component in self._async_checks:
                del self._async_checks[component]
            if component in self._component_weights:
                del self._component_weights[component]
            logger.info(f"Removed health check for component: {component}")

    def run_health_check(self) -> Dict[str, Any]:
        """
        Run all synchronous health checks and return comprehensive health status.

        Returns:
            Dict containing overall health status and component details
        """
        with self._lock:
            component_results = {}
            total_weight = 0.0
            weighted_score = 0.0

            # Run synchronous checks
            for component, check_func in self._checks.items():
                try:
                    start_time = time.time()
                    result = check_func()
                    result.response_time = time.time() - start_time
                    component_results[component] = result

                    weight = self._component_weights.get(component, 1.0)
                    total_weight += weight
                    weighted_score += result.score * weight

                except Exception as e:
                    logger.error(f"Health check failed for {component}: {e}")
                    # Create failed health check result
                    failed_result = HealthCheck(
                        component=component,
                        status=HealthStatus.UNKNOWN,
                        score=0.0,
                        message=f"Health check failed: {e}",
                        timestamp=time.time(),
                    )
                    component_results[component] = failed_result

            # Calculate overall health score
            overall_score = weighted_score / total_weight if total_weight > 0 else 0.0

            # Determine overall status
            if overall_score >= 0.9:
                overall_status = HealthStatus.HEALTHY
            elif overall_score >= 0.7:
                overall_status = HealthStatus.DEGRADED
            elif overall_score >= 0.3:
                overall_status = HealthStatus.UNHEALTHY
            else:
                overall_status = HealthStatus.UNKNOWN

            result = {
                "overall_status": overall_status.value,
                "overall_score": overall_score,
                "components": {
                    name: {
                        "status": check.status.value,
                        "score": check.score,
                        "message": check.message,
                        "timestamp": check.timestamp,
                        "response_time": check.response_time,
                        "details": check.details,
                    }
                    for name, check in component_results.items()
                },
                "timestamp": time.time(),
            }

            # Store in history
            self._health_history.append(result)

            return result

    async def run_async_health_check(self) -> Dict[str, Any]:
        """
        Run all health checks (sync and async) and return comprehensive health status.

        Returns:
            Dict containing overall health status and component details
        """
        with self._lock:
            component_results = {}
            total_weight = 0.0
            weighted_score = 0.0

            # Run synchronous checks
            for component, check_func in self._checks.items():
                try:
                    start_time = time.time()
                    result = check_func()
                    result.response_time = time.time() - start_time
                    component_results[component] = result

                    weight = self._component_weights.get(component, 1.0)
                    total_weight += weight
                    weighted_score += result.score * weight

                except Exception as e:
                    logger.error(f"Health check failed for {component}: {e}")
                    failed_result = HealthCheck(
                        component=component,
                        status=HealthStatus.UNKNOWN,
                        score=0.0,
                        message=f"Health check failed: {e}",
                        timestamp=time.time(),
                    )
                    component_results[component] = failed_result

            # Run asynchronous checks
            for component, check_func in self._async_checks.items():
                try:
                    start_time = time.time()
                    result = await check_func()
                    result.response_time = time.time() - start_time
                    component_results[component] = result

                    weight = self._component_weights.get(component, 1.0)
                    total_weight += weight
                    weighted_score += result.score * weight

                except Exception as e:
                    logger.error(f"Async health check failed for {component}: {e}")
                    failed_result = HealthCheck(
                        component=component,
                        status=HealthStatus.UNKNOWN,
                        score=0.0,
                        message=f"Async health check failed: {e}",
                        timestamp=time.time(),
                    )
                    component_results[component] = failed_result

            # Calculate overall health score
            overall_score = weighted_score / total_weight if total_weight > 0 else 0.0

            # Determine overall status
            if overall_score >= 0.9:
                overall_status = HealthStatus.HEALTHY
            elif overall_score >= 0.7:
                overall_status = HealthStatus.DEGRADED
            elif overall_score >= 0.3:
                overall_status = HealthStatus.UNHEALTHY
            else:
                overall_status = HealthStatus.UNKNOWN

            result = {
                "overall_status": overall_status.value,
                "overall_score": overall_score,
                "components": {
                    name: {
                        "status": check.status.value,
                        "score": check.score,
                        "message": check.message,
                        "timestamp": check.timestamp,
                        "response_time": check.response_time,
                        "details": check.details,
                    }
                    for name, check in component_results.items()
                },
                "timestamp": time.time(),
            }

            # Store in history
            self._health_history.append(result)

            return result

    def get_health_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent health check history."""
        with self._lock:
            return list(self._health_history)[-limit:]

    def get_component_health(self, component: str) -> Optional[HealthCheck]:
        """Get current health status for a specific component."""
        with self._lock:
            if component in self._checks:
                try:
                    return self._checks[component]()
                except Exception as e:
                    logger.error(f"Failed to get health for {component}: {e}")
            return None


class FastAPIMetricsMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for automatic HTTP metrics collection.

    Automatically tracks:
    - Request count by method, endpoint, and status code
    - Request duration histograms
    - Active connections
    - Error rates by endpoint
    """

    def __init__(self, app: ASGIApp, metrics_registry: MetricsRegistry):
        super().__init__(app)
        self.metrics = metrics_registry

    async def dispatch(self, request: Request, call_next) -> Response:
        # Track active connections
        self.metrics.increment_active_connections()

        start_time = time.time()

        try:
            response = await call_next(request)
            duration = time.time() - start_time

            # Record HTTP metrics
            self.metrics.record_http_request(
                method=request.method,
                endpoint=request.url.path,
                status_code=response.status_code,
                duration=duration
            )

            return response

        except Exception as e:
            duration = time.time() - start_time

            # Record failed request
            self.metrics.record_http_request(
                method=request.method,
                endpoint=request.url.path,
                status_code=500,  # Internal server error
                duration=duration
            )

            # Re-raise the exception
            raise

        finally:
            # Always decrement active connections
            self.metrics.decrement_active_connections()


# Convenience functions for easy metric recording
_default_registry = None
_default_alert_manager = None
_default_health_checker = None


def get_registry() -> MetricsRegistry:
    """Get the default metrics registry."""
    global _default_registry
    if _default_registry is None:
        _default_registry = MetricsRegistry()
    return _default_registry


def get_alert_manager() -> AlertManager:
    """Get the default alert manager."""
    global _default_alert_manager
    if _default_alert_manager is None:
        _default_alert_manager = AlertManager(get_registry())
    return _default_alert_manager


def get_health_checker() -> HealthChecker:
    """Get the default health checker."""
    global _default_health_checker
    if _default_health_checker is None:
        _default_health_checker = HealthChecker(get_registry())
    return _default_health_checker


def increment_counter(
    name: str, value: int = 1, labels: Optional[Dict[str, str]] = None
) -> None:
    """Increment a counter metric."""
    get_registry().counter(name, value, labels)


def set_gauge(name: str, value: float, labels: Optional[Dict[str, str]] = None) -> None:
    """Set a gauge metric value."""
    get_registry().gauge(name, value, labels)


def record_histogram(
    name: str, value: float, labels: Optional[Dict[str, str]] = None
) -> None:
    """Record a value in a histogram metric."""
    get_registry().histogram(name, value, labels)


def record_timer(
    name: str, duration: float, labels: Optional[Dict[str, str]] = None
) -> None:
    """Record a timer duration."""
    get_registry().timer(name, duration, labels)


def time_function(
    name: str, labels: Optional[Dict[str, str]] = None
) -> Callable:
    """
    Decorator to time function execution and record as a metric.

    Args:
        name: Metric name for the timer
        labels: Optional labels for the metric

    Returns:
        Decorated function that records execution time
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                record_timer(name, duration, labels)
                return result
            except Exception as e:
                duration = time.time() - start_time
                record_timer(f"{name}_error", duration, labels)
                raise e
        return wrapper
    return decorator


def start_monitoring() -> None:
    """Start the alert monitoring system."""
    get_alert_manager().start_monitoring()


def stop_monitoring() -> None:
    """Stop the alert monitoring system."""
    get_alert_manager().stop_monitoring()


def get_metrics_snapshot() -> Dict[str, Any]:
    """Get a comprehensive snapshot of all current metrics."""
    return get_registry().get_all_metrics()


def get_alerts_snapshot() -> Dict[str, Any]:
    """Get current alert status and statistics."""
    return get_alert_manager().get_alert_stats()


def get_health_snapshot() -> Dict[str, Any]:
    """Get current health status across all components."""
    return get_health_checker().run_health_check()


async def get_async_health_snapshot() -> Dict[str, Any]:
    """Get current health status across all components (async)."""
    return await get_health_checker().run_async_health_check()


# FastAPI dependencies
def get_metrics_registry() -> MetricsRegistry:
    """FastAPI dependency to inject metrics registry."""
    return get_registry()


def get_alert_manager_dep() -> AlertManager:
    """FastAPI dependency to inject alert manager."""
    return get_alert_manager()


def get_health_checker_dep() -> HealthChecker:
    """FastAPI dependency to inject health checker."""
    return get_health_checker()


# Lifespan context manager for FastAPI
@asynccontextmanager
async def lifespan(app):
    """FastAPI lifespan context manager for monitoring initialization."""
    # Startup
    start_monitoring()
    logger.info("Monitoring system started")

    yield

    # Shutdown
    stop_monitoring()
    logger.info("Monitoring system stopped")


logger.info("Comprehensive FastAPI monitoring system initialized and ready")