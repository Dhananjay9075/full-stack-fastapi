"""
Comprehensive Unit Tests for FastAPI Metrics System

Tests cover:
- HTTP request metrics collection and middleware
- FastAPI-specific metrics registry features
- Async health check operations
- FastAPI middleware integration
- Lifespan management and monitoring lifecycle

Test Count: 15+ individual test methods
Coverage Areas: FastAPI integration, HTTP metrics, async operations
"""

import asyncio
import unittest
import time
from unittest.mock import patch, MagicMock, AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from monitoring.metrics import (
    MetricsRegistry, AlertManager, HealthChecker,
    AlertSeverity, HealthStatus, AlertRule,
    FastAPIMetricsMiddleware, lifespan,
    increment_counter, set_gauge, record_histogram, record_timer, time_function,
    get_registry, get_alert_manager, get_health_checker
)


class TestFastAPIMetricsRegistry(unittest.TestCase):
    """Test FastAPI-specific metrics registry features."""

    def setUp(self):
        """Set up test fixtures."""
        self.registry = MetricsRegistry(max_history=100)

    def tearDown(self):
        """Clean up after tests."""
        self.registry.clear_all()

    def test_http_request_recording(self):
        """Test HTTP request metrics recording."""
        # Record some HTTP requests
        self.registry.record_http_request("GET", "/api/users", 200, 0.125)
        self.registry.record_http_request("POST", "/api/users", 201, 0.089)
        self.registry.record_http_request("GET", "/api/users/123", 404, 0.045)
        self.registry.record_http_request("PUT", "/api/users/123", 500, 0.234)

        http_metrics = self.registry.get_http_metrics()

        # Check total requests
        self.assertEqual(http_metrics["total_requests"], 4)

        # Check requests by status
        self.assertEqual(http_metrics["requests_by_status"][200], 1)
        self.assertEqual(http_metrics["requests_by_status"][201], 1)
        self.assertEqual(http_metrics["requests_by_status"][404], 1)
        self.assertEqual(http_metrics["requests_by_status"][500], 1)

        # Check duration statistics
        duration_stats = http_metrics["duration_stats"]
        self.assertIsNotNone(duration_stats)
        self.assertEqual(duration_stats["count"], 4)
        self.assertAlmostEqual(duration_stats["mean"], 0.12325, places=5)

    def test_active_connections_tracking(self):
        """Test active connections increment/decrement."""
        # Start with 0 connections
        self.assertEqual(self.registry._active_connections, 0)

        # Increment connections
        self.registry.increment_active_connections()
        self.assertEqual(self.registry._active_connections, 1)
        self.assertEqual(self.registry.get_gauge("active_connections"), 1)

        self.registry.increment_active_connections()
        self.assertEqual(self.registry._active_connections, 2)

        # Decrement connections
        self.registry.decrement_active_connections()
        self.assertEqual(self.registry._active_connections, 1)

        self.registry.decrement_active_connections()
        self.assertEqual(self.registry._active_connections, 0)

    def test_comprehensive_http_metrics_snapshot(self):
        """Test comprehensive HTTP metrics in snapshot."""
        # Record HTTP metrics
        self.registry.record_http_request("GET", "/health", 200, 0.05)
        self.registry.increment_active_connections()

        # Add some regular metrics
        self.registry.counter("api_requests_total", 100)

        snapshot = self.registry.get_all_metrics()

        # Check HTTP metrics are included
        self.assertIn("http", snapshot)
        http_data = snapshot["http"]

        self.assertEqual(http_data["total_requests"], 1)
        self.assertEqual(http_data["active_connections"], 1)
        self.assertEqual(http_data["requests_by_status"][200], 1)

        # Check regular metrics are still there
        self.assertEqual(snapshot["counters"]["api_requests_total"], 100)


class TestFastAPIMiddleware(unittest.TestCase):
    """Test FastAPI middleware functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.registry = MetricsRegistry()
        self.app = FastAPI()
        self.app.add_middleware(FastAPIMetricsMiddleware, metrics_registry=self.registry)

        @self.app.get("/test")
        async def test_endpoint():
            return {"message": "test"}

        @self.app.post("/error")
        async def error_endpoint():
            raise ValueError("Test error")

        self.client = TestClient(self.app)

    def test_successful_request_metrics(self):
        """Test middleware records successful request metrics."""
        initial_requests = self.registry.get_http_metrics()["total_requests"]

        response = self.client.get("/test")
        self.assertEqual(response.status_code, 200)

        http_metrics = self.registry.get_http_metrics()
        self.assertEqual(http_metrics["total_requests"], initial_requests + 1)
        self.assertEqual(http_metrics["requests_by_status"][200], 1)

    def test_error_request_metrics(self):
        """Test middleware records error request metrics."""
        initial_requests = self.registry.get_http_metrics()["total_requests"]

        response = self.client.post("/error")
        self.assertEqual(response.status_code, 500)

        http_metrics = self.registry.get_http_metrics()
        self.assertEqual(http_metrics["total_requests"], initial_requests + 1)
        self.assertEqual(http_metrics["requests_by_status"][500], 1)

    def test_connection_tracking(self):
        """Test middleware tracks active connections."""
        # Make multiple concurrent requests
        responses = []
        for _ in range(3):
            response = self.client.get("/test")
            responses.append(response)
            self.assertEqual(response.status_code, 200)

        # All connections should be closed after requests
        http_metrics = self.registry.get_http_metrics()
        self.assertEqual(http_metrics["active_connections"], 0)

    def test_request_duration_recording(self):
        """Test middleware records request durations."""
        response = self.client.get("/test")
        self.assertEqual(response.status_code, 200)

        http_metrics = self.registry.get_http_metrics()
        duration_stats = http_metrics["duration_stats"]

        self.assertIsNotNone(duration_stats)
        self.assertEqual(duration_stats["count"], 1)
        self.assertGreater(duration_stats["mean"], 0)


class TestAsyncHealthChecks(unittest.TestCase):
    """Test async health check functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.registry = MetricsRegistry()
        self.health_checker = HealthChecker(self.registry)

    def test_sync_health_check_still_works(self):
        """Test that sync health checks still work."""
        from monitoring.metrics import HealthCheck

        def sync_check():
            return HealthCheck(
                component="sync_test",
                status=HealthStatus.HEALTHY,
                score=0.9,
                message="Sync check passed",
                timestamp=time.time(),
                details={"sync": True}
            )

        self.health_checker.add_check("sync_test", sync_check)

        result = self.health_checker.run_health_check()
        self.assertIn("sync_test", result["components"])
        self.assertEqual(result["components"]["sync_test"]["status"], HealthStatus.HEALTHY.value)

    def test_async_health_check_registration(self):
        """Test async health check registration."""
        async def async_check():
            await asyncio.sleep(0.01)  # Simulate async work
            return {
                "component": "async_test",
                "status": HealthStatus.HEALTHY.value,
                "score": 0.95,
                "message": "Async check passed",
                "timestamp": time.time(),
                "details": {"async": True}
            }

        self.health_checker.add_async_check("async_test", async_check)

        # Verify it's registered
        self.assertIn("async_test", self.health_checker._async_checks)

    async def test_async_health_check_execution(self):
        """Test async health check execution."""
        async def async_check():
            return {
                "component": "async_exec_test",
                "status": HealthStatus.HEALTHY.value,
                "score": 0.85,
                "message": "Async execution test",
                "timestamp": time.time(),
                "details": {"executed": True}
            }

        self.health_checker.add_async_check("async_exec_test", async_check)

        result = await self.health_checker.run_async_health_check()

        self.assertIn("async_exec_test", result["components"])
        component_result = result["components"]["async_exec_test"]
        self.assertEqual(component_result["status"], HealthStatus.HEALTHY.value)
        self.assertEqual(component_result["score"], 0.85)

    async def test_mixed_sync_async_health_checks(self):
        """Test running both sync and async health checks together."""
        def sync_check():
            return {
                "component": "sync_component",
                "status": HealthStatus.HEALTHY.value,
                "score": 0.9,
                "message": "Sync component healthy",
                "timestamp": time.time(),
                "details": {}
            }

        async def async_check():
            await asyncio.sleep(0.001)  # Minimal async work
            return {
                "component": "async_component",
                "status": HealthStatus.DEGRADED.value,
                "score": 0.7,
                "message": "Async component degraded",
                "timestamp": time.time(),
                "details": {}
            }

        self.health_checker.add_check("sync_component", sync_check, weight=1.0)
        self.health_checker.add_async_check("async_component", async_check, weight=1.0)

        result = await self.health_checker.run_async_health_check()

        # Both components should be present
        self.assertIn("sync_component", result["components"])
        self.assertIn("async_component", result["components"])

        # Overall score should be average: (0.9 + 0.7) / 2 = 0.8
        self.assertAlmostEqual(result["overall_score"], 0.8, places=1)

    async def test_async_health_check_error_handling(self):
        """Test async health check error handling."""
        async def failing_async_check():
            raise Exception("Async health check failed")

        self.health_checker.add_async_check("failing_async", failing_async_check)

        result = await self.health_checker.run_async_health_check()

        self.assertIn("failing_async", result["components"])
        component_result = result["components"]["failing_async"]
        self.assertEqual(component_result["status"], HealthStatus.UNKNOWN.value)
        self.assertEqual(component_result["score"], 0.0)
        self.assertIn("Async health check failed", component_result["message"])


class TestFastAPILifespan(unittest.TestCase):
    """Test FastAPI lifespan management."""

    def test_lifespan_context_manager(self):
        """Test lifespan context manager functionality."""
        # Test that lifespan is properly defined
        self.assertIsNotNone(lifespan)

    @patch('monitoring.metrics.start_monitoring')
    @patch('monitoring.metrics.stop_monitoring')
    async def test_lifespan_execution(self, mock_stop, mock_start):
        """Test lifespan context manager execution."""
        async with lifespan:
            # Should start monitoring on enter
            mock_start.assert_called_once()

        # Should stop monitoring on exit
        mock_stop.assert_called_once()


class TestFastAPIIntegration(unittest.TestCase):
    """Test full FastAPI integration with monitoring."""

    def setUp(self):
        """Set up complete FastAPI app with monitoring."""
        self.app = FastAPI(lifespan=lifespan)

        # Add monitoring middleware
        registry = get_registry()
        self.app.add_middleware(FastAPIMetricsMiddleware, metrics_registry=registry)

        # Add test routes
        @self.app.get("/api/test")
        async def test_endpoint():
            return {"status": "ok"}

        @self.app.get("/api/slow")
        async def slow_endpoint():
            await asyncio.sleep(0.1)
            return {"status": "slow"}

        @self.app.post("/api/data")
        async def data_endpoint():
            return {"data": "created"}

        self.client = TestClient(self.app)

    def test_full_request_lifecycle_metrics(self):
        """Test complete request lifecycle with metrics collection."""
        registry = get_registry()
        initial_requests = registry.get_http_metrics()["total_requests"]

        # Make various requests
        responses = []
        responses.append(self.client.get("/api/test"))
        responses.append(self.client.post("/api/data"))
        responses.append(self.client.get("/api/slow"))

        # All should be successful
        for response in responses:
            self.assertEqual(response.status_code, 200)

        # Check metrics were recorded
        http_metrics = registry.get_http_metrics()
        final_requests = http_metrics["total_requests"]

        self.assertEqual(final_requests, initial_requests + 3)
        self.assertEqual(http_metrics["requests_by_status"][200], 3)

        # Check duration stats exist
        duration_stats = http_metrics["duration_stats"]
        self.assertIsNotNone(duration_stats)
        self.assertEqual(duration_stats["count"], 3)

    def test_concurrent_request_handling(self):
        """Test concurrent request handling with metrics."""
        import threading

        registry = get_registry()
        initial_requests = registry.get_http_metrics()["total_requests"]

        results = []

        def make_request():
            response = self.client.get("/api/test")
            results.append(response.status_code)

        # Make concurrent requests
        threads = []
        for _ in range(5):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        # All requests should succeed
        self.assertEqual(len(results), 5)
        self.assertTrue(all(status == 200 for status in results))

        # Check metrics
        http_metrics = registry.get_http_metrics()
        final_requests = http_metrics["total_requests"]
        self.assertEqual(final_requests, initial_requests + 5)


class TestFastAPIDependencies(unittest.TestCase):
    """Test FastAPI dependency injection for monitoring components."""

    def test_registry_dependency(self):
        """Test metrics registry dependency."""
        registry = get_registry()
        self.assertIsInstance(registry, MetricsRegistry)

    def test_alert_manager_dependency(self):
        """Test alert manager dependency."""
        alert_manager = get_alert_manager()
        self.assertIsInstance(alert_manager, AlertManager)

    def test_health_checker_dependency(self):
        """Test health checker dependency."""
        health_checker = get_health_checker()
        self.assertIsInstance(health_checker, HealthChecker)


class TestMonitoringConvenienceFunctions(unittest.TestCase):
    """Test FastAPI-specific convenience functions."""

    def setUp(self):
        """Set up test fixtures."""
        # Clear registry before each test
        registry = get_registry()
        registry.clear_all()

    def test_increment_counter_convenience(self):
        """Test increment_counter in FastAPI context."""
        increment_counter("fastapi_requests", 5, {"endpoint": "/api/test"})

        registry = get_registry()
        self.assertEqual(registry.get_counter("fastapi_requests"), 5)

    def test_record_timer_with_decorator(self):
        """Test timer decorator in FastAPI context."""
        @time_function("fastapi_operation", {"component": "test"})
        def test_operation():
            time.sleep(0.01)  # Small delay
            return "done"

        result = test_operation()
        self.assertEqual(result, "done")

        registry = get_registry()
        stats = registry.get_timer_stats("fastapi_operation")
        self.assertIsNotNone(stats)
        self.assertEqual(stats["count"], 1)
        self.assertGreater(stats["mean"], 0)


if __name__ == "__main__":
    unittest.main()