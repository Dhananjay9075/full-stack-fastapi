"""
Comprehensive Metrics, Alerting, and Health Monitoring System for Full-Stack FastAPI

This module provides enterprise-grade observability features optimized for FastAPI applications:
- Async-compatible metrics collection with thread-safe operations
- FastAPI dependency injection integration
- SQLAlchemy database monitoring
- REST API performance tracking
- Configurable alerting with severity levels and cooldowns
- Multi-dimensional health assessment with scoring
- Comprehensive error handling and structured logging

Author: Full-Stack FastAPI Development Team
License: MIT License
"""

import asyncio
import threading
import time
import logging
from typing import Dict, List, Optional, Callable, Any, Union, AsyncContextManager, Awaitable
from dataclasses import dataclass, field
from enum import Enum
from collections import deque
import json
import statistics
from contextlib import asynccontextmanager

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


class AsyncMetricsRegistry:
    """
    Async-compatible metrics registry with bounded history storage and FastAPI integration.

    Optimized for FastAPI applications with:
    - Async-safe operations using locks
    - FastAPI dependency injection support
    - SQLAlchemy query monitoring
    - HTTP request/response tracking
    - Background task monitoring
    - Configurable history limits to prevent memory leaks
    """

    def __init__(self, max_history: int = 10000):
        """
        Initialize the async metrics registry.

        Args:
            max_history: Maximum number of metric values to store per metric
        """
        self._lock = asyncio.Lock()
        self._max_history = max_history
        self._counters: Dict[str, int] = {}
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, deque] = {}
        self._timers: Dict[str, deque] = {}
        self._raw_metrics: Dict[str, deque] = {}

        # Metadata for metric types
        self._metric_types: Dict[str, str] = {}

        # FastAPI-specific metrics
        self._http_requests: Dict[str, deque] = {}
        self._db_queries: Dict[str, deque] = {}

        logger.info(f"Initialized AsyncMetricsRegistry with max_history={max_history}")

    async def counter(
        self, name: str, value: int = 1, labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        Increment an async counter metric.

        Args:
            name: Metric name
            value: Value to increment by (default: 1)
            labels: Optional labels for metric categorization
        """
        async with self._lock:
            if name not in self._counters:
                self._counters[name] = 0
                self._metric_types[name] = "counter"

            self._counters[name] += value

            # Store raw metric for history
            await self._store_raw_metric(name, self._counters[name], labels or {})

            logger.debug(
                f"Counter {name} incremented by {value}, new value: {self._counters[name]}"
            )

    async def gauge(
        self, name: str, value: float, labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        Set an async gauge metric value.

        Args:
            name: Metric name
            value: Gauge value to set
            labels: Optional labels for metric categorization
        """
        async with self._lock:
            self._gauges[name] = value
            self._metric_types[name] = "gauge"
            await self._store_raw_metric(name, value, labels or {})

            logger.debug(f"Gauge {name} set to {value}")

    async def histogram(
        self, name: str, value: float, labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        Add a value to an async histogram metric.

        Args:
            name: Metric name
            value: Value to add to histogram
            labels: Optional labels for metric categorization
        """
        async with self._lock:
            if name not in self._histograms:
                self._histograms[name] = deque(maxlen=self._max_history)
                self._metric_types[name] = "histogram"

            self._histograms[name].append(value)
            await self._store_raw_metric(name, value, labels or {})

            logger.debug(f"Histogram {name} added value {value}")

    async def timer(
        self, name: str, duration: float, labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        Record an async timer/duration metric.

        Args:
            name: Metric name
            duration: Duration in seconds
            labels: Optional labels for metric categorization
        """
        async with self._lock:
            if name not in self._timers:
                self._timers[name] = deque(maxlen=self._max_history)
                self._metric_types[name] = "timer"

            self._timers[name].append(duration)
            await self._store_raw_metric(name, duration, labels or {})

            logger.debug(f"Timer {name} recorded duration {duration}")

    async def http_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration: float,
        labels: Optional[Dict[str, str]] = None,
    ) -> None:
        """
        Record an HTTP request metric.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            status_code: HTTP status code
            duration: Request duration in seconds
            labels: Optional additional labels
        """
        metric_name = f"http_requests_{method.lower()}"
        await self.counter(
            metric_name,
            labels={"endpoint": endpoint, "status": str(status_code)} | (labels or {}),
        )

        # Record response time
        await self.histogram(
            "http_request_duration",
            duration,
            labels={"method": method, "endpoint": endpoint},
        )

        # Track status codes
        status_category = (
            "2xx"
            if 200 <= status_code < 300
            else "3xx"
            if 300 <= status_code < 400
            else "4xx"
            if 400 <= status_code < 500
            else "5xx"
        )
        await self.counter(
            f"http_responses_{status_category}", labels={"endpoint": endpoint}
        )

    async def db_query(
        self,
        operation: str,
        table: str,
        duration: float,
        labels: Optional[Dict[str, str]] = None,
    ) -> None:
        """
        Record a database query metric.

        Args:
            operation: Database operation (SELECT, INSERT, UPDATE, DELETE)
            table: Database table name
            duration: Query duration in seconds
            labels: Optional additional labels
        """
        metric_name = f"db_queries_{operation.lower()}"
        await self.counter(metric_name, labels={"table": table} | (labels or {}))

        # Record query time
        await self.histogram(
            "db_query_duration",
            duration,
            labels={"operation": operation, "table": table},
        )

    async def _store_raw_metric(
        self, name: str, value: Union[int, float], labels: Dict[str, str]
    ) -> None:
        """Store raw metric value with timestamp for historical analysis."""
        if name not in self._raw_metrics:
            self._raw_metrics[name] = deque(maxlen=self._max_history)

        metric_value = MetricValue(
            name=name, value=value, timestamp=time.time(), labels=labels
        )

        self._raw_metrics[name].append(metric_value)

    async def get_counter(self, name: str) -> int:
        """Get current counter value."""
        async with self._lock:
            return self._counters.get(name, 0)

    async def get_gauge(self, name: str) -> float:
        """Get current gauge value."""
        async with self._lock:
            return self._gauges.get(name, 0.0)

    async def get_histogram_stats(self, name: str) -> Optional[Dict[str, float]]:
        """Get statistical summary of histogram values."""
        async with self._lock:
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
            }

    async def get_timer_stats(self, name: str) -> Optional[Dict[str, float]]:
        """Get statistical summary of timer values."""
        async with self._lock:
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
            }

    async def get_all_metrics(self) -> Dict[str, Any]:
        """Get comprehensive snapshot of all metrics."""
        async with self._lock:
            result = {
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "histograms": {},
                "timers": {},
                "timestamp": time.time(),
            }

            # Add histogram statistics
            for name in self._histograms:
                stats = await self.get_histogram_stats(name)
                if stats:
                    result["histograms"][name] = stats

            # Add timer statistics
            for name in self._timers:
                stats = await self.get_timer_stats(name)
                if stats:
                    result["timers"][name] = stats

            return result

    async def clear_all(self) -> None:
        """Clear all metrics (useful for testing)."""
        async with self._lock:
            self._counters.clear()
            self._gauges.clear()
            self._histograms.clear()
            self._timers.clear()
            self._raw_metrics.clear()
            self._http_requests.clear()
            self._db_queries.clear()
            self._metric_types.clear()
            logger.info("All metrics cleared")


class AsyncAlertManager:
    """
    Async-compatible alert management system with FastAPI integration.

    Features:
    - Async rule evaluation with background monitoring
    - FastAPI dependency injection support
    - Configurable alert rules with cooldown prevention
    - Severity-based prioritization
    - Integration with metrics registry
    """

    def __init__(self, metrics_registry: AsyncMetricsRegistry):
        """
        Initialize the async alert manager.

        Args:
            metrics_registry: Async metrics registry to monitor
        """
        self._lock = asyncio.Lock()
        self._metrics = metrics_registry
        self._rules: Dict[str, AlertRule] = {}
        self._active_alerts: Dict[str, Alert] = {}
        self._alert_history: deque = deque(maxlen=1000)

        # Background monitoring
        self._monitoring_task: Optional[asyncio.Task] = None
        self._stop_monitoring = asyncio.Event()
        self._check_interval = 30  # seconds

        logger.info("Initialized AsyncAlertManager")

    async def add_rule(self, rule: AlertRule) -> None:
        """
        Add an alert rule to the monitoring system.

        Args:
            rule: Alert rule configuration
        """
        async with self._lock:
            self._rules[rule.name] = rule
            logger.info(f"Added alert rule: {rule.name}")

    async def remove_rule(self, rule_name: str) -> None:
        """
        Remove an alert rule.

        Args:
            rule_name: Name of the rule to remove
        """
        async with self._lock:
            if rule_name in self._rules:
                del self._rules[rule_name]
                logger.info(f"Removed alert rule: {rule_name}")

    async def start_monitoring(self) -> None:
        """Start the background monitoring task."""
        if self._monitoring_task and not self._monitoring_task.done():
            logger.warning("Alert monitoring already running")
            return

        self._stop_monitoring.clear()
        self._monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Started async alert monitoring")

    async def stop_monitoring(self) -> None:
        """Stop the background monitoring task."""
        if self._monitoring_task:
            self._stop_monitoring.set()
            try:
                await asyncio.wait_for(self._monitoring_task, timeout=5.0)
            except asyncio.TimeoutError:
                self._monitoring_task.cancel()
            logger.info("Stopped async alert monitoring")

    async def _monitoring_loop(self) -> None:
        """Background monitoring loop that checks all rules periodically."""
        while not self._stop_monitoring.is_set():
            try:
                await self._check_all_rules()
            except Exception as e:
                logger.error(f"Error in async alert monitoring loop: {e}")

            await asyncio.sleep(self._check_interval)

    async def _check_all_rules(self) -> None:
        """Check all enabled alert rules against current metrics."""
        async with self._lock:
            for rule in self._rules.values():
                if rule.enabled:
                    await self._check_rule(rule)

    async def _check_rule(self, rule: AlertRule) -> None:
        """Check a single alert rule and trigger alerts if needed."""
        try:
            # Get current metric value
            value = await self._get_metric_value(rule.metric_name)
            if value is None:
                return

            # Evaluate condition
            if self._evaluate_condition(rule.condition, value):
                await self._trigger_alert(rule, value)
            else:
                await self._resolve_alert_if_exists(rule.name)

        except Exception as e:
            logger.error(f"Error checking rule {rule.name}: {e}")

    async def _get_metric_value(self, metric_name: str) -> Optional[Union[int, float]]:
        """Get current value for a metric."""
        # Check different metric types
        if hasattr(self._metrics, "get_counter"):
            value = await self._metrics.get_counter(metric_name)
            if value != 0:
                return value

        if hasattr(self._metrics, "get_gauge"):
            value = await self._metrics.get_gauge(metric_name)
            if value != 0.0:
                return value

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

    async def _trigger_alert(self, rule: AlertRule, value: Union[int, float]) -> None:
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

    async def _resolve_alert_if_exists(self, rule_name: str) -> None:
        """Resolve an active alert if the condition is no longer met."""
        if rule_name in self._active_alerts:
            alert = self._active_alerts[rule_name]
            alert.resolved = True
            alert.resolved_timestamp = time.time()

            del self._active_alerts[rule_name]

            logger.info(f"Alert resolved: {rule_name}")

    async def get_active_alerts(self) -> List[Alert]:
        """Get list of currently active alerts."""
        async with self._lock:
            return list(self._active_alerts.values())

    async def get_alert_history(self, limit: int = 100) -> List[Alert]:
        """Get recent alert history."""
        async with self._lock:
            return list(self._alert_history)[-limit:]

    async def get_alert_stats(self) -> Dict[str, Any]:
        """Get alert statistics."""
        async with self._lock:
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


class AsyncHealthChecker:
    """
    Async-compatible health assessment system optimized for FastAPI.

    Provides comprehensive health monitoring for:
    - FastAPI application components
    - Database connectivity
    - External service dependencies
    - Background task health
    - Resource utilization
    """

    def __init__(self, metrics_registry: AsyncMetricsRegistry):
        """
        Initialize the async health checker.

        Args:
            metrics_registry: Async metrics registry for health data
        """
        self._lock = asyncio.Lock()
        self._metrics = metrics_registry
        self._checks: Dict[str, Callable[[], Awaitable[HealthCheck]]] = {}
        self._health_history: deque = deque(maxlen=100)
        self._component_weights: Dict[str, float] = {}

        logger.info("Initialized AsyncHealthChecker")

    async def add_check(
        self,
        component: str,
        check_func: Callable[[], Awaitable[HealthCheck]],
        weight: float = 1.0,
    ) -> None:
        """
        Add an async health check for a component.

        Args:
            component: Component name
            check_func: Async function that performs the health check
            weight: Weight for this component in overall health scoring (0.0-1.0)
        """
        async with self._lock:
            self._checks[component] = check_func
            self._component_weights[component] = weight
            logger.info(f"Added async health check for component: {component}")

    async def remove_check(self, component: str) -> None:
        """
        Remove a health check for a component.

        Args:
            component: Component name to remove
        """
        async with self._lock:
            if component in self._checks:
                del self._checks[component]
                del self._component_weights[component]
                logger.info(f"Removed health check for component: {component}")

    async def run_health_check(self) -> Dict[str, Any]:
        """
        Run all async health checks and return comprehensive health status.

        Returns:
            Dict containing overall health status and component details
        """
        async with self._lock:
            component_results = {}
            total_weight = 0.0
            weighted_score = 0.0

            # Run all checks concurrently
            tasks = []
            for component, check_func in self._checks.items():
                task = asyncio.create_task(self._run_check_safe(component, check_func))
                tasks.append(task)

            # Wait for all checks to complete
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Process results
            for component, result in zip(self._checks.keys(), results):
                if isinstance(result, Exception):
                    # Handle check failures
                    failed_result = HealthCheck(
                        component=component,
                        status=HealthStatus.UNKNOWN,
                        score=0.0,
                        message=f"Health check failed: {str(result)}",
                        timestamp=time.time(),
                    )
                    component_results[component] = failed_result
                else:
                    component_results[component] = result

                # Calculate weighted score
                weight = self._component_weights.get(component, 1.0)
                total_weight += weight
                weighted_score += component_results[component].score * weight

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
                        "details": check.details,
                    }
                    for name, check in component_results.items()
                },
                "timestamp": time.time(),
            }

            # Store in history
            self._health_history.append(result)

            return result

    async def _run_check_safe(
        self, component: str, check_func: Callable[[], Awaitable[HealthCheck]]
    ) -> HealthCheck:
        """Safely run a health check with error handling."""
        try:
            return await check_func()
        except Exception as e:
            logger.error(f"Health check failed for {component}: {e}")
            return HealthCheck(
                component=component,
                status=HealthStatus.UNKNOWN,
                score=0.0,
                message=f"Health check failed: {str(e)}",
                timestamp=time.time(),
            )

    async def get_health_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent health check history."""
        async with self._lock:
            return list(self._health_history)[-limit:]

    async def get_component_health(self, component: str) -> Optional[HealthCheck]:
        """Get current health status for a specific component."""
        async with self._lock:
            if component in self._checks:
                try:
                    return await self._checks[component]()
                except Exception as e:
                    logger.error(f"Failed to get health for {component}: {e}")
            return None


# Global instances for FastAPI dependency injection
_metrics_registry: Optional[AsyncMetricsRegistry] = None
_alert_manager: Optional[AsyncAlertManager] = None
_health_checker: Optional[AsyncHealthChecker] = None


async def get_metrics_registry() -> AsyncMetricsRegistry:
    """FastAPI dependency for metrics registry."""
    global _metrics_registry
    if _metrics_registry is None:
        _metrics_registry = AsyncMetricsRegistry()
    return _metrics_registry


async def get_alert_manager() -> AsyncAlertManager:
    """FastAPI dependency for alert manager."""
    global _alert_manager
    if _alert_manager is None:
        registry = await get_metrics_registry()
        _alert_manager = AsyncAlertManager(registry)
    return _alert_manager


async def get_health_checker() -> AsyncHealthChecker:
    """FastAPI dependency for health checker."""
    global _health_checker
    if _health_checker is None:
        registry = await get_metrics_registry()
        _health_checker = AsyncHealthChecker(registry)
    return _health_checker


# Convenience functions for easy metric recording
async def increment_counter(
    name: str, value: int = 1, labels: Optional[Dict[str, str]] = None
) -> None:
    """Increment a counter metric."""
    registry = await get_metrics_registry()
    await registry.counter(name, value, labels)


async def set_gauge(
    name: str, value: float, labels: Optional[Dict[str, str]] = None
) -> None:
    """Set a gauge metric value."""
    registry = await get_metrics_registry()
    await registry.gauge(name, value, labels)


async def record_histogram(
    name: str, value: float, labels: Optional[Dict[str, str]] = None
) -> None:
    """Record a value in a histogram metric."""
    registry = await get_metrics_registry()
    await registry.histogram(name, value, labels)


async def record_timer(
    name: str, duration: float, labels: Optional[Dict[str, str]] = None
) -> None:
    """Record a timer duration."""
    registry = await get_metrics_registry()
    await registry.timer(name, duration, labels)


async def record_http_request(
    method: str,
    endpoint: str,
    status_code: int,
    duration: float,
    labels: Optional[Dict[str, str]] = None,
) -> None:
    """Record an HTTP request metric."""
    registry = await get_metrics_registry()
    await registry.http_request(method, endpoint, status_code, duration, labels)


async def record_db_query(
    operation: str, table: str, duration: float, labels: Optional[Dict[str, str]] = None
) -> None:
    """Record a database query metric."""
    registry = await get_metrics_registry()
    await registry.db_query(operation, table, duration, labels)


@asynccontextmanager
async def time_async_function(name: str, labels: Optional[Dict[str, str]] = None):
    """
    Async context manager to time function execution.

    Usage:
        async with time_async_function("my_function"):
            await my_async_function()
    """
    start_time = time.time()
    try:
        yield
    finally:
        duration = time.time() - start_time
        await record_timer(name, duration, labels)


async def start_monitoring() -> None:
    """Start the alert monitoring system."""
    alert_manager = await get_alert_manager()
    await alert_manager.start_monitoring()


async def stop_monitoring() -> None:
    """Stop the alert monitoring system."""
    alert_manager = await get_alert_manager()
    await alert_manager.stop_monitoring()


async def get_metrics_snapshot() -> Dict[str, Any]:
    """Get a comprehensive snapshot of all current metrics."""
    registry = await get_metrics_registry()
    return await registry.get_all_metrics()


async def get_alerts_snapshot() -> Dict[str, Any]:
    """Get current alert status and statistics."""
    alert_manager = await get_alert_manager()
    return await alert_manager.get_alert_stats()


async def get_health_snapshot() -> Dict[str, Any]:
    """Get current health status across all components."""
    health_checker = await get_health_checker()
    return await health_checker.run_health_check()


logger.info("Comprehensive FastAPI monitoring system initialized and ready")
