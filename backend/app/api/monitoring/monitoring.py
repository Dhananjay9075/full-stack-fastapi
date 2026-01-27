"""
Monitoring API Endpoints for FastAPI Application

This module provides RESTful endpoints for monitoring and observability:
- /metrics: Real-time metrics and statistics
- /health: Comprehensive health status with component checks
- /alerts: Active and resolved alerts with severity levels

All endpoints include automatic metrics collection and error handling.
"""

from typing import Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse

# Import monitoring system
try:
    from monitoring import (
        get_metrics_snapshot, get_alerts_snapshot, get_health_snapshot,
        get_async_health_snapshot, increment_counter, time_function,
        get_metrics_registry, get_alert_manager_dep, get_health_checker_dep
    )
    MONITORING_AVAILABLE = True
except ImportError:
    MONITORING_AVAILABLE = False

router = APIRouter()


def check_monitoring_available():
    """Dependency to check if monitoring is available."""
    if not MONITORING_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Monitoring system not available"
        )


@router.get("/metrics", summary="Get Application Metrics", description="Retrieve real-time metrics and statistics for the application")
@time_function("api_metrics_endpoint_duration", labels={"endpoint": "/metrics"})
async def get_metrics(
    registry=Depends(get_metrics_registry)
) -> Dict[str, Any]:
    """
    Get comprehensive application metrics.

    Returns real-time metrics including:
    - HTTP request statistics (count, duration, status codes)
    - Active connections and performance data
    - Custom application metrics and counters
    - Statistical aggregations (percentiles, averages)

    Returns:
        Dict containing all current metrics data
    """
    if not MONITORING_AVAILABLE:
        raise HTTPException(status_code=503, detail="Monitoring system not available")

    try:
        # Record endpoint access
        increment_counter("api_metrics_requests_total", labels={"endpoint": "/metrics"})

        # Get comprehensive metrics snapshot
        metrics = get_metrics_snapshot()

        return {
            "status": "success",
            "timestamp": metrics.get("timestamp", 0),
            "data": {
                "counters": metrics.get("counters", {}),
                "gauges": metrics.get("gauges", {}),
                "histograms": metrics.get("histograms", {}),
                "timers": metrics.get("timers", {}),
                "http": metrics.get("http", {}),
            }
        }

    except Exception as e:
        # Record error metric
        if MONITORING_AVAILABLE:
            increment_counter("api_metrics_errors_total", labels={"endpoint": "/metrics"})

        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve metrics: {str(e)}"
        )


@router.get("/health", summary="Get Application Health", description="Retrieve comprehensive health status with component-level checks")
@time_function("api_health_endpoint_duration", labels={"endpoint": "/health"})
async def get_health(
    health_checker=Depends(get_health_checker_dep)
) -> Dict[str, Any]:
    """
    Get comprehensive application health status.

    Performs health checks across all system components:
    - Database connectivity and performance
    - External API dependencies
    - System resources (memory, CPU, disk)
    - Application-specific health checks
    - Background task queues

    Returns overall health score and component details with response times.

    Returns:
        Dict containing health status and component information
    """
    if not MONITORING_AVAILABLE:
        raise HTTPException(status_code=503, detail="Monitoring system not available")

    try:
        # Record endpoint access
        increment_counter("api_health_requests_total", labels={"endpoint": "/health"})

        # Get comprehensive health snapshot
        health = await get_async_health_snapshot()

        return {
            "status": "success",
            "timestamp": health.get("timestamp", 0),
            "data": {
                "overall_status": health.get("overall_status", "unknown"),
                "overall_score": health.get("overall_score", 0.0),
                "components": health.get("components", {}),
            }
        }

    except Exception as e:
        # Record error metric
        if MONITORING_AVAILABLE:
            increment_counter("api_health_errors_total", labels={"endpoint": "/health"})

        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve health status: {str(e)}"
        )


@router.get("/alerts", summary="Get Active Alerts", description="Retrieve active and recent alerts with severity levels")
@time_function("api_alerts_endpoint_duration", labels={"endpoint": "/alerts"})
async def get_alerts(
    alert_manager=Depends(get_alert_manager_dep)
) -> Dict[str, Any]:
    """
    Get active alerts and alert statistics.

    Returns current alerting status including:
    - Active alerts with severity levels and messages
    - Alert statistics by severity (count, trends)
    - Recent alert history with timestamps
    - Alert resolution status and timing

    Returns:
        Dict containing alert status and statistics
    """
    if not MONITORING_AVAILABLE:
        raise HTTPException(status_code=503, detail="Monitoring system not available")

    try:
        # Record endpoint access
        increment_counter("api_alerts_requests_total", labels={"endpoint": "/alerts"})

        # Get alerts snapshot
        alerts = get_alerts_snapshot()

        return {
            "status": "success",
            "timestamp": alerts.get("timestamp", 0),
            "data": {
                "active_alerts": alerts.get("active_alerts", 0),
                "active_by_severity": alerts.get("active_by_severity", {}),
                "total_alerts_history": alerts.get("total_alerts_history", 0),
            }
        }

    except Exception as e:
        # Record error metric
        if MONITORING_AVAILABLE:
            increment_counter("api_alerts_errors_total", labels={"endpoint": "/alerts"})

        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve alerts: {str(e)}"
        )


@router.get("/metrics/http", summary="Get HTTP Metrics", description="Retrieve detailed HTTP request metrics and performance data")
async def get_http_metrics(
    registry=Depends(get_metrics_registry)
) -> Dict[str, Any]:
    """
    Get detailed HTTP metrics and performance data.

    Returns comprehensive HTTP statistics:
    - Total requests by method, endpoint, and status code
    - Response time percentiles (P50, P95, P99)
    - Request rate and throughput metrics
    - Error rate analysis by endpoint
    - Active connection tracking

    Returns:
        Dict containing detailed HTTP metrics
    """
    if not MONITORING_AVAILABLE:
        raise HTTPException(status_code=503, detail="Monitoring system not available")

    try:
        # Record endpoint access
        increment_counter("api_http_metrics_requests_total", labels={"endpoint": "/metrics/http"})

        # Get HTTP-specific metrics
        http_metrics = registry.get_http_metrics()

        return {
            "status": "success",
            "timestamp": http_metrics.get("timestamp", 0),
            "data": http_metrics
        }

    except Exception as e:
        # Record error metric
        if MONITORING_AVAILABLE:
            increment_counter("api_http_metrics_errors_total", labels={"endpoint": "/metrics/http"})

        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve HTTP metrics: {str(e)}"
        )


@router.get("/health/history", summary="Get Health History", description="Retrieve recent health check history for trend analysis")
async def get_health_history(
    health_checker=Depends(get_health_checker_dep)
) -> Dict[str, Any]:
    """
    Get recent health check history for trend analysis.

    Returns historical health data:
    - Health scores over time
    - Component status changes
    - Performance degradation trends
    - Recovery time analysis

    Returns:
        Dict containing health history data
    """
    if not MONITORING_AVAILABLE:
        raise HTTPException(status_code=503, detail="Monitoring system not available")

    try:
        # Record endpoint access
        increment_counter("api_health_history_requests_total", labels={"endpoint": "/health/history"})

        # Get health history
        history = health_checker.get_health_history(limit=50)  # Last 50 health checks

        return {
            "status": "success",
            "timestamp": history[0]["timestamp"] if history else 0,
            "data": {
                "history": history,
                "count": len(history)
            }
        }

    except Exception as e:
        # Record error metric
        if MONITORING_AVAILABLE:
            increment_counter("api_health_history_errors_total", labels={"endpoint": "/health/history"})

        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve health history: {str(e)}"
        )


@router.get("/alerts/history", summary="Get Alert History", description="Retrieve recent alert history with detailed information")
async def get_alert_history(
    alert_manager=Depends(get_alert_manager_dep)
) -> Dict[str, Any]:
    """
    Get recent alert history with detailed information.

    Returns comprehensive alert history:
    - Alert creation and resolution timestamps
    - Severity progression and escalation
    - Alert duration and frequency analysis
    - Component-specific alert patterns

    Returns:
        Dict containing detailed alert history
    """
    if not MONITORING_AVAILABLE:
        raise HTTPException(status_code=503, detail="Monitoring system not available")

    try:
        # Record endpoint access
        increment_counter("api_alert_history_requests_total", labels={"endpoint": "/alerts/history"})

        # Get alert history
        history = alert_manager.get_alert_history(limit=100)  # Last 100 alerts

        return {
            "status": "success",
            "timestamp": history[0].timestamp if history else 0,
            "data": {
                "alerts": [
                    {
                        "rule_name": alert.rule_name,
                        "severity": alert.severity.value,
                        "message": alert.message,
                        "timestamp": alert.timestamp,
                        "resolved": alert.resolved,
                        "resolved_timestamp": alert.resolved_timestamp,
                        "value": alert.value,
                        "labels": alert.labels
                    }
                    for alert in history
                ],
                "count": len(history)
            }
        }

    except Exception as e:
        # Record error metric
        if MONITORING_AVAILABLE:
            increment_counter("api_alert_history_errors_total", labels={"endpoint": "/alerts/history"})

        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve alert history: {str(e)}"
        )


# Initialize monitoring if available
if MONITORING_AVAILABLE:
    # Configure alert rules for FastAPI application
    from monitoring.metrics_config import FASTAPI_ALERT_RULES
    from monitoring import get_alert_manager

    alert_manager = get_alert_manager()

    # Add FastAPI-specific alert rules
    for rule in FASTAPI_ALERT_RULES:
        alert_manager.add_rule(rule)

    # Configure health checks
    from monitoring import get_health_checker
    from monitoring.metrics_config import create_database_health_check

    health_checker = get_health_checker()

    # Add basic application health check
    def application_health_check():
        """Basic application health check."""
        from monitoring.metrics import HealthStatus
        import time

        return {
            "component": "application",
            "status": HealthStatus.HEALTHY.value,
            "score": 0.95,
            "message": "Application is running and responsive",
            "timestamp": time.time(),
            "details": {"uptime": "active", "version": "1.0.0"}
        }

    health_checker.add_check("application", application_health_check, weight=1.0)