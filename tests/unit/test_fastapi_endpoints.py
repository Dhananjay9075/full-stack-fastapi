"""
Unit Tests for FastAPI Monitoring Endpoints

Tests cover:
- Metrics endpoint responses and data formatting
- Health endpoint with component status
- Alerts endpoint with severity filtering
- Error handling for unavailable monitoring
- Authentication and authorization (when applicable)
- Response time monitoring for endpoints themselves

Test Count: 12+ individual test methods
Coverage Areas: REST API functionality, data serialization, error scenarios
"""

import unittest
import json
import time
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from monitoring.metrics import (
    MetricsRegistry, AlertManager, HealthChecker,
    AlertSeverity, HealthStatus, AlertRule, Alert
)


class TestMonitoringEndpointsBase(unittest.TestCase):
    """Base test class for monitoring endpoints."""

    def setUp(self):
        """Set up test fixtures with monitoring enabled."""
        # Create mock monitoring components
        self.registry = MetricsRegistry()
        self.alert_manager = AlertManager(self.registry)
        self.health_checker = HealthChecker(self.registry)

        # Add some test data
        self.registry.counter("test_counter", 42)
        self.registry.gauge("test_gauge", 3.14)
        self.registry.histogram("test_histogram", 1.5)

        # Add health check
        def test_health_check():
            return {
                "component": "test_component",
                "status": HealthStatus.HEALTHY.value,
                "score": 0.95,
                "message": "Test component healthy",
                "timestamp": time.time(),
                "details": {"version": "1.0.0"}
            }

        self.health_checker.add_check("test_component", test_health_check)

        # Add alert rule and trigger alert
        alert_rule = AlertRule(
            name="test_alert",
            description="Test alert",
            metric_name="test_gauge",
            condition="value > 3.0",
            severity=AlertSeverity.WARNING,
            cooldown_seconds=60
        )
        self.alert_manager.add_rule(alert_rule)
        # Trigger the alert
        self.alert_manager._check_all_rules()

        # Create FastAPI app with monitoring endpoints
        self.app = FastAPI()

        # Mock monitoring functions directly
        with patch('monitoring.metrics.get_metrics_snapshot', return_value=self.registry.get_all_metrics()), \
             patch('monitoring.metrics.get_alerts_snapshot', return_value=self.alert_manager.get_alert_stats()), \
             patch('monitoring.metrics.get_async_health_snapshot', return_value=self.health_checker.run_health_check()), \
             patch('monitoring.metrics.increment_counter'), \
             patch('monitoring.metrics.time_function'):

            # Create simplified endpoints for testing
            @self.app.get("/monitoring/metrics")
            async def get_metrics():
                return {
                    "status": "success",
                    "timestamp": 0,
                    "data": get_metrics_snapshot()
                }

            @self.app.get("/monitoring/health")
            async def get_health():
                return {
                    "status": "success",
                    "timestamp": 0,
                    "data": await get_async_health_snapshot()
                }

            @self.app.get("/monitoring/alerts")
            async def get_alerts():
                return {
                    "status": "success",
                    "timestamp": 0,
                    "data": get_alerts_snapshot()
                }

            @self.app.get("/monitoring/metrics/http")
            async def get_http_metrics():
                return {
                    "status": "success",
                    "timestamp": 0,
                    "data": self.registry.get_http_metrics()
                }

        self.client = TestClient(self.app)

    def tearDown(self):
        """Clean up after tests."""
        self.registry.clear_all()


class TestMetricsEndpoint(TestMonitoringEndpointsBase):
    """Test metrics endpoint functionality."""

    def test_metrics_endpoint_success(self):
        """Test successful metrics endpoint response."""
        response = self.client.get("/monitoring/metrics")

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("status", data)
        self.assertEqual(data["status"], "success")
        self.assertIn("timestamp", data)
        self.assertIn("data", data)

        metrics_data = data["data"]
        self.assertIn("counters", metrics_data)
        self.assertIn("gauges", metrics_data)
        self.assertIn("histograms", metrics_data)
        self.assertIn("timers", metrics_data)

    def test_metrics_endpoint_data_accuracy(self):
        """Test that metrics endpoint returns accurate data."""
        response = self.client.get("/monitoring/metrics")

        self.assertEqual(response.status_code, 200)
        data = response.json()

        metrics_data = data["data"]

        # Check our test data is present
        self.assertEqual(metrics_data["counters"]["test_counter"], 42)
        self.assertEqual(metrics_data["gauges"]["test_gauge"], 3.14)

    def test_metrics_endpoint_response_format(self):
        """Test metrics endpoint response format compliance."""
        response = self.client.get("/monitoring/metrics")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "application/json")

        data = response.json()

        # Validate response structure
        required_fields = ["status", "timestamp", "data"]
        for field in required_fields:
            self.assertIn(field, data)

        # Validate data structure
        metrics_data = data["data"]
        required_metric_types = ["counters", "gauges", "histograms", "timers"]
        for metric_type in required_metric_types:
            self.assertIn(metric_type, metrics_data)
            self.assertIsInstance(metrics_data[metric_type], dict)


class TestHealthEndpoint(TestMonitoringEndpointsBase):
    """Test health endpoint functionality."""

    def test_health_endpoint_success(self):
        """Test successful health endpoint response."""
        response = self.client.get("/monitoring/health")

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("status", data)
        self.assertEqual(data["status"], "success")
        self.assertIn("timestamp", data)
        self.assertIn("data", data)

    def test_health_endpoint_component_data(self):
        """Test health endpoint includes component information."""
        response = self.client.get("/monitoring/health")

        self.assertEqual(response.status_code, 200)
        data = response.json()

        health_data = data["data"]
        self.assertIn("overall_status", health_data)
        self.assertIn("overall_score", health_data)
        self.assertIn("components", health_data)

        # Check our test component
        components = health_data["components"]
        self.assertIn("test_component", components)

        component_data = components["test_component"]
        self.assertIn("status", component_data)
        self.assertIn("score", component_data)
        self.assertIn("message", component_data)

    def test_health_endpoint_score_calculation(self):
        """Test health endpoint calculates overall score correctly."""
        response = self.client.get("/monitoring/health")

        self.assertEqual(response.status_code, 200)
        data = response.json()

        health_data = data["data"]
        self.assertIsInstance(health_data["overall_score"], (int, float))
        self.assertGreaterEqual(health_data["overall_score"], 0.0)
        self.assertLessEqual(health_data["overall_score"], 1.0)


class TestAlertsEndpoint(TestMonitoringEndpointsBase):
    """Test alerts endpoint functionality."""

    def test_alerts_endpoint_success(self):
        """Test successful alerts endpoint response."""
        response = self.client.get("/monitoring/alerts")

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("status", data)
        self.assertEqual(data["status"], "success")
        self.assertIn("timestamp", data)
        self.assertIn("data", data)

    def test_alerts_endpoint_statistics(self):
        """Test alerts endpoint includes alert statistics."""
        response = self.client.get("/monitoring/alerts")

        self.assertEqual(response.status_code, 200)
        data = response.json()

        alerts_data = data["data"]
        self.assertIn("active_alerts", alerts_data)
        self.assertIn("active_by_severity", alerts_data)
        self.assertIn("total_alerts_history", alerts_data)

        # Check data types
        self.assertIsInstance(alerts_data["active_alerts"], int)
        self.assertIsInstance(alerts_data["active_by_severity"], dict)
        self.assertIsInstance(alerts_data["total_alerts_history"], int)

    def test_alerts_endpoint_with_active_alerts(self):
        """Test alerts endpoint when alerts are active."""
        # Ensure we have an active alert
        active_alerts = self.alert_manager.get_active_alerts()
        self.assertGreater(len(active_alerts), 0)

        response = self.client.get("/monitoring/alerts")

        self.assertEqual(response.status_code, 200)
        data = response.json()

        alerts_data = data["data"]
        self.assertGreaterEqual(alerts_data["active_alerts"], 1)


class TestHTTPMetricsEndpoint(TestMonitoringEndpointsBase):
    """Test HTTP-specific metrics endpoint."""

    def test_http_metrics_endpoint_success(self):
        """Test successful HTTP metrics endpoint response."""
        response = self.client.get("/monitoring/metrics/http")

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("status", data)
        self.assertEqual(data["status"], "success")
        self.assertIn("timestamp", data)
        self.assertIn("data", data)

    def test_http_metrics_endpoint_data_structure(self):
        """Test HTTP metrics endpoint data structure."""
        response = self.client.get("/monitoring/metrics/http")

        self.assertEqual(response.status_code, 200)
        data = response.json()

        http_data = data["data"]
        expected_fields = [
            "total_requests", "requests_by_status",
            "active_connections", "duration_stats"
        ]

        for field in expected_fields:
            self.assertIn(field, http_data)


class TestMonitoringDisabled(unittest.TestCase):
    """Test endpoints when monitoring is disabled."""

    def setUp(self):
        """Set up app with monitoring disabled."""
        self.app = FastAPI()

        with patch('app.api.monitoring.monitoring.MONITORING_AVAILABLE', False):
            from app.api.monitoring.monitoring import router as monitoring_router
            self.app.include_router(monitoring_router, prefix="/monitoring", tags=["monitoring"])

        self.client = TestClient(self.app)

    def test_endpoints_return_503_when_disabled(self):
        """Test all monitoring endpoints return 503 when monitoring is disabled."""
        endpoints = [
            "/monitoring/metrics",
            "/monitoring/health",
            "/monitoring/alerts",
            "/monitoring/metrics/http"
        ]

        for endpoint in endpoints:
            response = self.client.get(endpoint)
            self.assertEqual(response.status_code, 503)

            data = response.json()
            self.assertIn("detail", data)
            self.assertIn("not available", data["detail"].lower())


class TestEndpointErrorHandling(unittest.TestCase):
    """Test endpoint error handling scenarios."""

    def setUp(self):
        """Set up app with error conditions."""
        self.app = FastAPI()

        with patch('app.api.monitoring.monitoring.MONITORING_AVAILABLE', True):
            from app.api.monitoring.monitoring import router as monitoring_router
            self.app.include_router(monitoring_router, prefix="/monitoring", tags=["monitoring"])

        self.client = TestClient(self.app)

    @patch('app.api.monitoring.monitoring.get_metrics_snapshot')
    def test_metrics_endpoint_error_handling(self, mock_get_metrics):
        """Test metrics endpoint handles errors gracefully."""
        mock_get_metrics.side_effect = Exception("Database connection failed")

        response = self.client.get("/monitoring/metrics")

        self.assertEqual(response.status_code, 500)
        data = response.json()
        self.assertIn("detail", data)
        self.assertIn("Failed to retrieve metrics", data["detail"])

    @patch('app.api.monitoring.monitoring.get_async_health_snapshot')
    def test_health_endpoint_error_handling(self, mock_get_health):
        """Test health endpoint handles errors gracefully."""
        mock_get_health.side_effect = Exception("Health check system failure")

        response = self.client.get("/monitoring/health")

        self.assertEqual(response.status_code, 500)
        data = response.json()
        self.assertIn("detail", data)
        self.assertIn("Failed to retrieve health", data["detail"])


class TestEndpointPerformance(unittest.TestCase):
    """Test endpoint performance characteristics."""

    def setUp(self):
        """Set up performance test fixtures."""
        self.app = FastAPI()
        self.registry = MetricsRegistry()

        # Add substantial test data
        for i in range(100):
            self.registry.counter(f"counter_{i}", i)
            self.registry.gauge(f"gauge_{i}", i * 0.01)

        with patch('app.api.monitoring.monitoring.MONITORING_AVAILABLE', True):
            with patch('app.api.monitoring.monitoring.get_metrics_snapshot', return_value=self.registry.get_all_metrics()):
                from app.api.monitoring.monitoring import router as monitoring_router
                self.app.include_router(monitoring_router, prefix="/monitoring", tags=["monitoring"])

        self.client = TestClient(self.app)

    def test_metrics_endpoint_performance(self):
        """Test metrics endpoint can handle substantial data."""
        import time

        start_time = time.time()

        for _ in range(5):
            response = self.client.get("/monitoring/metrics")
            self.assertEqual(response.status_code, 200)

        end_time = time.time()
        total_time = end_time - start_time

        # Should complete within reasonable time
        self.assertLess(total_time, 1.0)  # 1 second for 5 requests

        # Verify data integrity
        response = self.client.get("/monitoring/metrics")
        data = response.json()
        self.assertIn("data", data)


class TestEndpointIntegration(unittest.TestCase):
    """Test endpoint integration with real monitoring components."""

    def setUp(self):
        """Set up complete integration test."""
        self.registry = MetricsRegistry()
        self.alert_manager = AlertManager(self.registry)
        self.health_checker = HealthChecker(self.registry)

        # Set up realistic data
        self.registry.record_http_request("GET", "/api/test", 200, 0.05)
        self.registry.record_http_request("POST", "/api/data", 201, 0.15)
        self.registry.record_http_request("GET", "/api/error", 500, 0.02)

        # Add health checks
        def db_health_check():
            return {
                "component": "database",
                "status": HealthStatus.HEALTHY.value,
                "score": 0.9,
                "message": "Database healthy",
                "timestamp": time.time(),
                "details": {"connections": 5}
            }

        self.health_checker.add_check("database", db_health_check)

        # Create FastAPI app
        self.app = FastAPI()

        with patch('app.api.monitoring.monitoring.MONITORING_AVAILABLE', True):
            with patch('app.api.monitoring.monitoring.get_metrics_snapshot', return_value=self.registry.get_all_metrics()):
                with patch('app.api.monitoring.monitoring.get_alerts_snapshot', return_value=self.alert_manager.get_alert_stats()):
                    with patch('app.api.monitoring.monitoring.get_async_health_snapshot', return_value=self.health_checker.run_health_check()):
                        from app.api.monitoring.monitoring import router as monitoring_router
                        self.app.include_router(monitoring_router, prefix="/monitoring", tags=["monitoring"])

        self.client = TestClient(self.app)

    def test_full_endpoint_integration(self):
        """Test all endpoints work together with real data."""
        # Test metrics
        metrics_response = self.client.get("/monitoring/metrics")
        self.assertEqual(metrics_response.status_code, 200)
        metrics_data = metrics_response.json()

        # Should have HTTP metrics
        http_metrics = metrics_data["data"]["http"]
        self.assertEqual(http_metrics["total_requests"], 3)
        self.assertEqual(http_metrics["requests_by_status"][200], 1)
        self.assertEqual(http_metrics["requests_by_status"][201], 1)
        self.assertEqual(http_metrics["requests_by_status"][500], 1)

        # Test health
        health_response = self.client.get("/monitoring/health")
        self.assertEqual(health_response.status_code, 200)
        health_data = health_response.json()

        # Should have database component
        self.assertIn("database", health_data["data"]["components"])

        # Test alerts
        alerts_response = self.client.get("/monitoring/alerts")
        self.assertEqual(alerts_response.status_code, 200)
        alerts_data = alerts_response.json()

        # Should have valid structure
        self.assertIn("active_alerts", alerts_data["data"])


if __name__ == "__main__":
    unittest.main()