# Comprehensive Monitoring and Alerting System for Full Stack FastAPI

## Overview

This package provides enterprise-grade observability features for FastAPI applications, implementing comprehensive monitoring, alerting, and health checking capabilities optimized for web applications.

## Features

### 🔍 **Real-time Metrics Collection**
- **Counters**: Monotonically increasing values (API requests, errors, database queries)
- **Gauges**: Point-in-time measurements (active connections, memory usage, queue sizes)
- **Histograms**: Statistical distributions (response times, payload sizes, query durations)
- **Timers**: Duration measurements with percentiles (P50, P95, P99)

### 🚨 **Intelligent Alerting System**
- **Rule-based Alerts**: Configurable thresholds with custom conditions
- **Severity Levels**: INFO, WARNING, ERROR, CRITICAL with appropriate actions
- **Cooldown Prevention**: Avoid alert storms with configurable cooldown periods
- **Background Monitoring**: Continuous evaluation without blocking application performance

### 🏥 **Multi-dimensional Health Checks**
- **Component Monitoring**: Database, Redis, external APIs, file systems, background tasks
- **Weighted Scoring**: Overall health calculated from component health scores
- **Async Support**: Non-blocking health checks for FastAPI applications
- **Historical Tracking**: Health trends and performance degradation detection

### ⚡ **FastAPI Integration**
- **Automatic HTTP Metrics**: Middleware captures all HTTP requests/responses
- **Dependency Injection**: Seamless integration with FastAPI's dependency system
- **RESTful Endpoints**: `/metrics`, `/health`, `/alerts` for operational visibility
- **Circuit Breaker Protection**: Database and external API resilience patterns

### 🔧 **Circuit Breaker Protection**
- **Automatic Failure Detection**: Open circuits when services become unhealthy
- **Recovery Logic**: Half-open state testing for service restoration
- **Configurable Thresholds**: Failure counts, timeouts, success requirements
- **State Monitoring**: Real-time circuit breaker status and statistics

## Quick Start

### Installation

```bash
# Add to your FastAPI project
pip install -e monitoring/
```

### Basic Usage

```python
from fastapi import FastAPI
from monitoring import (
    FastAPIMetricsMiddleware, lifespan,
    increment_counter, set_gauge, record_histogram
)

app = FastAPI(lifespan=lifespan)

# Add monitoring middleware
from monitoring import get_registry
app.add_middleware(FastAPIMetricsMiddleware, metrics_registry=get_registry)

@app.get("/api/data")
async def get_data():
    # Record custom metrics
    increment_counter("api_requests_total", labels={"endpoint": "/api/data"})
    record_histogram("data_processing_time", processing_time)

    return {"data": "example"}
```

### REST API Endpoints

The monitoring system automatically provides these endpoints:

- `GET /monitoring/metrics` - Real-time metrics and statistics
- `GET /monitoring/health` - Comprehensive health status
- `GET /monitoring/alerts` - Active alerts and statistics
- `GET /monitoring/metrics/http` - Detailed HTTP metrics
- `GET /monitoring/health/history` - Health check history
- `GET /monitoring/alerts/history` - Alert history

## Configuration

### Alert Rules

Configure monitoring rules for your application:

```python
from monitoring import get_alert_manager, FASTAPI_ALERT_RULES

alert_manager = get_alert_manager()

# Add predefined FastAPI alert rules
for rule in FASTAPI_ALERT_RULES:
    alert_manager.add_rule(rule)

# Or create custom rules
from monitoring.metrics_config import create_fastapi_alert_rule, AlertSeverity

custom_rule = create_fastapi_alert_rule(
    name="custom_high_cpu",
    description="CPU usage above 90%",
    metric_name="system_cpu_usage_percent",
    condition="value > 90.0",
    severity=AlertSeverity.CRITICAL,
    cooldown_seconds=300
)
alert_manager.add_rule(custom_rule)
```

### Health Checks

Add custom health checks for your components:

```python
from monitoring import get_health_checker
from monitoring.metrics_config import create_database_health_check

health_checker = get_health_checker()

# Add database health check
health_checker.add_check(
    "database",
    create_database_health_check(your_db_session_factory),
    weight=1.0
)

# Add custom health check
def custom_service_check():
    # Your health check logic
    return {
        "component": "my_service",
        "status": "healthy",
        "score": 0.95,
        "message": "Service is operating normally",
        "timestamp": time.time(),
        "details": {"connections": 42}
    }

health_checker.add_check("my_service", custom_service_check)
```

### Circuit Breakers

Protect external services with circuit breakers:

```python
from monitoring.circuit_breaker import create_api_circuit_breaker

# Create circuit breaker for external API
api_breaker = create_api_circuit_breaker("external_payment_api")

@app.post("/api/payment")
async def process_payment(payment_data: dict):
    # Circuit breaker protects the external call
    result = api_breaker.call(lambda: external_payment_api.process(payment_data))
    return result
```

## API Reference

### Core Classes

#### MetricsRegistry
Thread-safe metrics collection and storage.

```python
registry = MetricsRegistry(max_history=10000)

# Record metrics
registry.counter("requests_total", 1, {"method": "GET"})
registry.gauge("active_connections", 42)
registry.histogram("response_time", 0.234, {"endpoint": "/api"})
registry.timer("db_query_duration", 0.045)
```

#### AlertManager
Rule-based alerting with background monitoring.

```python
alert_manager = AlertManager(registry)
alert_manager.add_rule(your_alert_rule)
alert_manager.start_monitoring()

# Check active alerts
active_alerts = alert_manager.get_active_alerts()
stats = alert_manager.get_alert_stats()
```

#### HealthChecker
Multi-dimensional health assessment.

```python
health_checker = HealthChecker(registry)
health_checker.add_check("component", health_check_function)

# Run health checks
health = health_checker.run_health_check()  # Sync
health = await health_checker.run_async_health_check()  # Async
```

### Convenience Functions

```python
from monitoring import (
    increment_counter, set_gauge, record_histogram, record_timer,
    time_function, get_metrics_snapshot, get_health_snapshot
)

# Easy metric recording
increment_counter("api_calls", labels={"version": "v1"})
set_gauge("memory_usage", 85.5)
record_histogram("request_size", 1024)
record_timer("operation_duration", 0.123)

# Function timing decorator
@time_function("my_function_duration", labels={"module": "utils"})
def my_function():
    # Function implementation
    pass

# Get snapshots
metrics = get_metrics_snapshot()
health = get_health_snapshot()
alerts = get_alerts_snapshot()
```

### FastAPI Integration

#### Middleware
```python
from monitoring import FastAPIMetricsMiddleware

app.add_middleware(FastAPIMetricsMiddleware, metrics_registry=get_registry)
```

#### Lifespan Management
```python
from monitoring import lifespan

app = FastAPI(lifespan=lifespan)  # Automatically starts/stops monitoring
```

#### Dependency Injection
```python
from monitoring import get_metrics_registry, get_alert_manager_dep

@app.get("/metrics")
async def custom_metrics(registry=Depends(get_metrics_registry)):
    return registry.get_all_metrics()
```

## Pre-configured Alert Rules

The system includes comprehensive alert rules for FastAPI applications:

### HTTP Performance
- Response time P95/P99 thresholds
- Error rate monitoring (4xx, 5xx)
- Request rate limiting alerts

### Database Monitoring
- Connection pool utilization
- Query performance degradation
- Connection failure rates

### System Resources
- CPU usage alerts
- Memory usage thresholds
- Disk space monitoring
- SSL certificate expiry warnings

### Security & Reliability
- Authentication failure rates
- External API dependency failures
- Background task queue backlogs

## Best Practices

### 1. **Metric Naming**
Use consistent naming conventions:
```
{component}_{metric}_{type}
api_requests_total_counter
db_query_duration_histogram
cache_hit_rate_gauge
```

### 2. **Alert Rule Configuration**
- Set meaningful thresholds based on your application's baseline
- Use appropriate severity levels for different impact levels
- Configure reasonable cooldown periods to prevent alert fatigue

### 3. **Health Check Design**
- Keep health checks lightweight and fast (< 1 second)
- Include relevant diagnostic information in details
- Use appropriate weights for component criticality

### 4. **Circuit Breaker Tuning**
- Set failure thresholds based on your error tolerance
- Configure recovery timeouts appropriate for your services
- Monitor circuit breaker states in production

### 5. **Performance Considerations**
- Metrics are stored in memory with configurable limits
- Use background monitoring for rule evaluation
- Consider metric retention policies for long-running applications

## Troubleshooting

### Common Issues

**Metrics not appearing**: Check that middleware is properly configured and endpoints are being called.

**High memory usage**: Reduce `max_history` in MetricsRegistry or implement metric cleanup.

**Alert storms**: Increase cooldown periods or refine alert conditions.

**Circuit breaker not opening**: Verify expected exception types match actual exceptions.

### Debugging

```python
# Check monitoring status
registry = get_registry()
print(f"Total metrics: {len(registry._counters) + len(registry._gauges)}")

alert_manager = get_alert_manager()
active_alerts = alert_manager.get_active_alerts()
print(f"Active alerts: {len(active_alerts)}")

health_checker = get_health_checker()
health = health_checker.run_health_check()
print(f"Overall health: {health['overall_status']}")
```

## Examples

### Complete FastAPI Application with Monitoring

```python
from fastapi import FastAPI, Depends
from monitoring import (
    FastAPIMetricsMiddleware, lifespan,
    increment_counter, record_timer, time_function,
    get_metrics_snapshot, get_health_snapshot, get_alerts_snapshot
)

app = FastAPI(title="Monitored API", lifespan=lifespan)

# Add monitoring middleware
from monitoring import get_registry
app.add_middleware(FastAPIMetricsMiddleware, metrics_registry=get_registry)

# Include monitoring endpoints
from monitoring.endpoints import router as monitoring_router
app.include_router(monitoring_router, prefix="/monitoring")

@app.get("/api/users")
@time_function("api_users_duration", labels={"endpoint": "users"})
async def get_users():
    increment_counter("api_requests_total", labels={"endpoint": "users"})
    # Your implementation
    return {"users": []}

@app.get("/health")
async def health_check():
    """Custom health endpoint."""
    return get_health_snapshot()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

## Contributing

1. Follow the existing code style and patterns
2. Add comprehensive unit tests for new features
3. Update documentation for API changes
4. Ensure backward compatibility where possible

## License

MIT License - see LICENSE file for details.

## Support

For issues and questions:
- Check the troubleshooting section above
- Review the comprehensive test suite for examples
- Examine the API reference for implementation details