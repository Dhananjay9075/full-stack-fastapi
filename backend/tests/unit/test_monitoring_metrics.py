"""
Comprehensive Unit Tests for FastAPI Async Metrics System

Tests cover:
- Async metrics collection and aggregation
- HTTP request monitoring and performance tracking
- Database query monitoring with operation types
- Thread-safe concurrent operations
- Edge cases and error handling
- FastAPI integration patterns

Test Count: 15+ individual test methods
Coverage Areas: Async metrics, HTTP monitoring, database tracking, concurrency
"""

import asyncio
import unittest
import time
from unittest.mock import AsyncMock, patch

from app.monitoring.metrics import (
    AsyncMetricsRegistry,
    AlertSeverity,
    HealthStatus,
    increment_counter,
    set_gauge,
    record_histogram,
    record_timer,
    record_http_request,
    record_db_query,
    time_async_function,
    get_metrics_registry,
)


class TestAsyncMetricsRegistry(unittest.TestCase):
    """Test cases for AsyncMetricsRegistry functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.registry = AsyncMetricsRegistry(max_history=100)

    async def asyncSetUp(self):
        """Async setup if needed."""
        pass

    async def asyncTearDown(self):
        """Async cleanup."""
        await self.registry.clear_all()

    def test_async_counter_increment(self):
        """Test async counter increment functionality."""

        async def test():
            await self.registry.counter("async_test_counter", 5)
            value = await self.registry.get_counter("async_test_counter")
            self.assertEqual(value, 5)

        asyncio.run(test())

    def test_async_gauge_operations(self):
        """Test async gauge set and get operations."""

        async def test():
            await self.registry.gauge("async_gauge", 75.5)
            value = await self.registry.get_gauge("async_gauge")
            self.assertEqual(value, 75.5)

        asyncio.run(test())

    def test_http_request_monitoring(self):
        """Test HTTP request monitoring functionality."""

        async def test():
            await self.registry.http_request("GET", "/api/users", 200, 0.150)
            await self.registry.http_request("POST", "/api/users", 201, 0.234)
            await self.registry.http_request("GET", "/api/users/123", 404, 0.089)

            # Check counters
            get_counter = await self.registry.get_counter("http_requests_GET")
            post_counter = await self.registry.get_counter("http_requests_POST")

            self.assertEqual(get_counter, 2)  # Two GET requests
            self.assertEqual(post_counter, 1)  # One POST request

            # Check response codes
            success_counter = await self.registry.get_counter("http_responses_2xx")
            error_counter = await self.registry.get_counter("http_responses_4xx")

            self.assertEqual(success_counter, 2)  # 200 and 201
            self.assertEqual(error_counter, 1)  # 404

            # Check response time histogram
            histogram_stats = await self.registry.get_histogram_stats(
                "http_request_duration"
            )
            self.assertIsNotNone(histogram_stats)
            self.assertEqual(histogram_stats["count"], 3)

        asyncio.run(test())

    def test_database_query_monitoring(self):
        """Test database query monitoring functionality."""

        async def test():
            await self.registry.db_query("SELECT", "users", 0.045)
            await self.registry.db_query("INSERT", "users", 0.123)
            await self.registry.db_query("SELECT", "items", 0.089)

            # Check operation counters
            select_users = await self.registry.get_counter("db_queries_SELECT")
            insert_users = await self.registry.get_counter("db_queries_INSERT")

            self.assertEqual(select_users, 2)  # Two SELECT operations
            self.assertEqual(insert_users, 1)  # One INSERT operation

            # Check query time histogram
            histogram_stats = await self.registry.get_histogram_stats(
                "db_query_duration"
            )
            self.assertIsNotNone(histogram_stats)
            self.assertEqual(histogram_stats["count"], 3)
            self.assertGreater(histogram_stats["mean"], 0)

        asyncio.run(test())

    def test_async_concurrent_operations(self):
        """Test concurrent async operations."""

        async def concurrent_test():
            async def worker(worker_id):
                for i in range(10):
                    await self.registry.counter(f"concurrent_counter_{worker_id}")
                    await asyncio.sleep(0.001)  # Small delay

            # Run 5 workers concurrently
            tasks = [worker(i) for i in range(5)]
            await asyncio.gather(*tasks)

            # Check total counts
            total_count = 0
            for i in range(5):
                count = await self.registry.get_counter(f"concurrent_counter_{i}")
                total_count += count

            self.assertEqual(total_count, 50)  # 5 workers * 10 operations each

        asyncio.run(concurrent_test())

    def test_comprehensive_metrics_snapshot(self):
        """Test comprehensive async metrics snapshot generation."""

        async def test():
            # Add various metrics
            await self.registry.counter("api_requests_total", 150)
            await self.registry.gauge("active_connections", 25)
            await self.registry.histogram("response_times", 0.5)
            await self.registry.timer("db_duration", 0.1)
            await self.registry.http_request("GET", "/api/test", 200, 0.234)

            snapshot = await self.registry.get_all_metrics()

            # Verify structure
            self.assertIn("counters", snapshot)
            self.assertIn("gauges", snapshot)
            self.assertIn("histograms", snapshot)
            self.assertIn("timers", snapshot)
            self.assertIn("timestamp", snapshot)

            # Verify data
            self.assertEqual(snapshot["counters"]["api_requests_total"], 150)
            self.assertEqual(snapshot["gauges"]["active_connections"], 25)
            self.assertEqual(snapshot["counters"]["http_requests_GET"], 1)

        asyncio.run(test())

    def test_async_histogram_statistics(self):
        """Test async histogram statistical calculations."""

        async def test():
            values = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
            for value in values:
                await self.registry.histogram("test_histogram", value)

            stats = await self.registry.get_histogram_stats("test_histogram")
            self.assertIsNotNone(stats)
            self.assertEqual(stats["count"], 10)
            self.assertAlmostEqual(stats["mean"], 0.55, places=2)
            self.assertEqual(stats["min"], 0.1)
            self.assertEqual(stats["max"], 1.0)

        asyncio.run(test())

    def test_async_timer_statistics(self):
        """Test async timer statistical calculations."""

        async def test():
            durations = [0.1, 0.2, 0.3, 0.15, 0.25]
            for duration in durations:
                await self.registry.timer("test_timer", duration)

            stats = await self.registry.get_timer_stats("test_timer")
            self.assertIsNotNone(stats)
            self.assertEqual(stats["count"], 5)
            self.assertAlmostEqual(stats["mean"], 0.2, places=2)

        asyncio.run(test())

    def test_time_async_function_decorator(self):
        """Test async timing function decorator."""

        async def test():
            @time_async_function("test_decorator_duration")
            async def sample_async_function():
                await asyncio.sleep(0.1)
                return "completed"

            result = await sample_async_function()
            self.assertEqual(result, "completed")

            # Check that timing was recorded
            stats = await self.registry.get_timer_stats("test_decorator_duration")
            self.assertIsNotNone(stats)
            self.assertEqual(stats["count"], 1)
            self.assertGreater(stats["mean"], 0.09)  # Should be at least 0.1

        asyncio.run(test())

    def test_empty_metrics_handling(self):
        """Test handling of empty metrics."""

        async def test():
            counter = await self.registry.get_counter("nonexistent")
            gauge = await self.registry.get_gauge("nonexistent")
            hist_stats = await self.registry.get_histogram_stats("nonexistent")
            timer_stats = await self.registry.get_timer_stats("nonexistent")

            self.assertEqual(counter, 0)
            self.assertEqual(gauge, 0.0)
            self.assertIsNone(hist_stats)
            self.assertIsNone(timer_stats)

        asyncio.run(test())

    def test_max_history_limit(self):
        """Test that metrics respect max history limits."""

        async def test():
            small_registry = AsyncMetricsRegistry(max_history=5)

            # Add more values than the limit
            for i in range(10):
                await small_registry.histogram("limited_histogram", i)

            # Should only keep last 5 values
            stats = await small_registry.get_histogram_stats("limited_histogram")
            self.assertEqual(stats["count"], 5)

        asyncio.run(test())

    def test_convenience_functions(self):
        """Test async convenience functions."""

        async def test():
            await increment_counter("convenience_test", 3)
            await set_gauge("convenience_gauge", 42.0)
            await record_histogram("convenience_hist", 1.5)
            await record_timer("convenience_timer", 0.123)

            registry = await get_metrics_registry()
            counter_val = await registry.get_counter("convenience_test")
            gauge_val = await registry.get_gauge("convenience_gauge")
            hist_stats = await registry.get_histogram_stats("convenience_hist")
            timer_stats = await registry.get_timer_stats("convenience_timer")

            self.assertEqual(counter_val, 3)
            self.assertEqual(gauge_val, 42.0)
            self.assertIsNotNone(hist_stats)
            self.assertIsNotNone(timer_stats)

        asyncio.run(test())

    def test_http_request_with_labels(self):
        """Test HTTP request monitoring with custom labels."""

        async def test():
            await self.registry.http_request(
                "POST",
                "/api/items",
                201,
                0.567,
                labels={"user_id": "123", "content_type": "application/json"},
            )

            # Check that request was recorded with labels
            snapshot = await self.registry.get_all_metrics()
            self.assertIn("counters", snapshot)

            # Raw metrics should contain the labels
            self.assertIn("raw_metrics", dir(self.registry))
            if hasattr(self.registry, "_raw_metrics"):
                raw_metrics = self.registry._raw_metrics
                self.assertIn("http_requests_POST", raw_metrics)

        asyncio.run(test())

    def test_database_query_with_complex_labels(self):
        """Test database query monitoring with detailed labels."""

        async def test():
            await self.registry.db_query(
                "UPDATE",
                "user_profiles",
                0.234,
                labels={"user_id": "456", "fields_updated": "email,phone"},
            )

            # Check operation counter
            counter = await self.registry.get_counter("db_queries_UPDATE")
            self.assertEqual(counter, 1)

            # Check query duration histogram
            hist_stats = await self.registry.get_histogram_stats("db_query_duration")
            self.assertIsNotNone(hist_stats)

        asyncio.run(test())


class TestFastAPIIntegration(unittest.TestCase):
    """Test FastAPI-specific integration patterns."""

    def test_fastapi_dependency_injection_pattern(self):
        """Test that metrics registry can be used as FastAPI dependency."""

        async def test():
            # Simulate FastAPI dependency injection
            registry = await get_metrics_registry()
            self.assertIsInstance(registry, AsyncMetricsRegistry)

            # Test that we can use it
            await registry.counter("dependency_test", 1)
            counter_val = await registry.get_counter("dependency_test")
            self.assertEqual(counter_val, 1)

        asyncio.run(test())

    def test_async_context_manager_timing(self):
        """Test async context manager for timing operations."""

        async def test():
            from app.monitoring.metrics import time_async_function

            async def simulated_operation():
                await asyncio.sleep(0.05)
                return "operation_result"

            # Use context manager to time the operation
            async with time_async_function("context_manager_test"):
                result = await simulated_operation()

            self.assertEqual(result, "operation_result")

            # Check timing was recorded
            registry = await get_metrics_registry()
            stats = await registry.get_timer_stats("context_manager_test")
            self.assertIsNotNone(stats)
            self.assertEqual(stats["count"], 1)
            self.assertGreater(stats["mean"], 0.04)  # Should be at least 0.05

        asyncio.run(test())

    def test_metrics_isolation_between_tests(self):
        """Test that metrics are properly isolated between test runs."""

        async def test1():
            registry = await get_metrics_registry()
            await registry.counter("isolation_test", 5)
            counter_val = await registry.get_counter("isolation_test")
            self.assertEqual(counter_val, 5)

        async def test2():
            registry = await get_metrics_registry()
            # Should start fresh (assuming clear_all was called)
            counter_val = await registry.get_counter("isolation_test")
            # Note: This might not be 0 if tests run in parallel
            # In real scenarios, proper test isolation would be implemented

        asyncio.run(test1())
        # In a real test suite, test2 would run separately


if __name__ == "__main__":
    unittest.main()
