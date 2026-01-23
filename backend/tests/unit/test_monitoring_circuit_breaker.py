"""
Comprehensive Unit Tests for FastAPI Async Circuit Breaker System

Tests cover:
- Circuit breaker state transitions (closed/open/half-open)
- Async failure detection and recovery logic
- FastAPI integration patterns
- Concurrent operations under circuit breaker protection
- Exception type filtering and custom success conditions
- Health check integration

Test Count: 12+ individual test methods
Coverage Areas: Async circuit breaking, state management, FastAPI integration
"""

import asyncio
import unittest
import time
from unittest.mock import AsyncMock

from app.monitoring.circuit_breaker import (
    AsyncCircuitBreaker,
    CircuitBreakerState,
    CircuitBreakerOpenException,
    create_database_circuit_breaker,
    create_api_circuit_breaker,
    create_redis_circuit_breaker,
    circuit_breaker_health_check,
    protected_database_operation,
    protected_api_call,
)


class TestAsyncCircuitBreaker(unittest.TestCase):
    """Test cases for AsyncCircuitBreaker functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.breaker = AsyncCircuitBreaker(
            name="test_async_breaker",
            failure_threshold=3,
            recovery_timeout=1.0,
            success_threshold=2,
        )

    async def asyncTearDown(self):
        """Async cleanup."""
        # Reset breaker state if needed
        pass

    def test_async_initial_state(self):
        """Test that async circuit breaker starts in closed state."""

        async def test():
            state = await self.breaker.get_state()
            self.assertEqual(state, CircuitBreakerState.CLOSED)

            stats = await self.breaker.get_stats()
            self.assertEqual(stats["state"], "closed")
            self.assertEqual(stats["failure_count"], 0)
            self.assertEqual(stats["success_count"], 0)

        asyncio.run(test())

    def test_async_successful_operations(self):
        """Test successful async operations."""

        async def test():
            async def success_func():
                return "async_success"

            # Multiple successful calls
            for _ in range(5):
                result = await self.breaker.call(success_func)
                self.assertEqual(result, "async_success")

            # Should still be closed
            state = await self.breaker.get_state()
            self.assertEqual(state, CircuitBreakerState.CLOSED)

            stats = await self.breaker.get_stats()
            self.assertEqual(stats["total_successes"], 5)
            self.assertEqual(stats["consecutive_successes"], 5)

        asyncio.run(test())

    def test_async_failure_threshold(self):
        """Test async circuit breaker opens after failure threshold."""

        async def test():
            async def failure_func():
                raise ValueError("Async test failure")

            # Fail until threshold reached
            for i in range(3):
                with self.assertRaises(ValueError):
                    await self.breaker.call(failure_func)

            # Circuit should now be open
            state = await self.breaker.get_state()
            self.assertEqual(state, CircuitBreakerState.OPEN)

            stats = await self.breaker.get_stats()
            self.assertEqual(stats["failure_count"], 3)
            self.assertEqual(stats["state"], "open")

        asyncio.run(test())

    def test_async_open_circuit_blocks_calls(self):
        """Test that open async circuit breaker blocks calls."""

        async def test():
            # First open the circuit
            async def failure_func():
                raise ValueError("Test failure")

            for _ in range(3):
                with self.assertRaises(ValueError):
                    await self.breaker.call(failure_func)

            self.assertEqual(await self.breaker.get_state(), CircuitBreakerState.OPEN)

            # Now try successful operation - should be blocked
            async def success_func():
                return "should not execute"

            with self.assertRaises(CircuitBreakerOpenException):
                await self.breaker.call(success_func)

        asyncio.run(test())

    def test_async_recovery_mechanism(self):
        """Test async circuit breaker recovery mechanism."""

        async def test():
            # Open the circuit
            async def failure_func():
                raise ValueError("Test failure")

            for _ in range(3):
                with self.assertRaises(ValueError):
                    await self.breaker.call(failure_func)

            self.assertEqual(await self.breaker.get_state(), CircuitBreakerState.OPEN)

            # Wait for recovery timeout
            await asyncio.sleep(1.1)

            # Next call should transition to half-open
            async def success_func():
                return "recovery success"

            result = await self.breaker.call(success_func)
            self.assertEqual(result, "recovery success")
            self.assertEqual(
                await self.breaker.get_state(), CircuitBreakerState.HALF_OPEN
            )

        asyncio.run(test())

    def test_async_half_open_recovery(self):
        """Test successful recovery from async half-open state."""

        async def test():
            # Get to half-open state
            async def failure_func():
                raise ValueError("Test failure")

            for _ in range(3):
                with self.assertRaises(ValueError):
                    await self.breaker.call(failure_func)

            await asyncio.sleep(1.1)  # Recovery timeout

            # First success in half-open
            async def success_func():
                return "success"

            result = await self.breaker.call(success_func)
            self.assertEqual(result, "success")
            self.assertEqual(
                await self.breaker.get_state(), CircuitBreakerState.HALF_OPEN
            )

            # Second success should close the circuit
            result = await self.breaker.call(success_func)
            self.assertEqual(result, "success")
            self.assertEqual(await self.breaker.get_state(), CircuitBreakerState.CLOSED)

        asyncio.run(test())

    def test_async_exception_type_filtering(self):
        """Test async circuit breaker with specific exception types."""

        async def test():
            breaker = AsyncCircuitBreaker(
                name="exception_filter_test",
                failure_threshold=2,
                expected_exceptions=["ValueError"],
            )

            async def value_error_func():
                raise ValueError("Expected error")

            async def runtime_error_func():
                raise RuntimeError("Unexpected error")

            # ValueError should be counted as failure
            with self.assertRaises(ValueError):
                await breaker.call(value_error_func)

            with self.assertRaises(ValueError):
                await breaker.call(value_error_func)

            # Circuit should be open
            self.assertEqual(await breaker.get_state(), CircuitBreakerState.OPEN)

            # RuntimeError should also be counted (all exceptions if not specified)
            with self.assertRaises(RuntimeError):
                await breaker.call(runtime_error_func)

        asyncio.run(test())

    def test_async_manual_state_control(self):
        """Test manual state control for async circuit breaker."""

        async def test():
            # Test force open
            await self.breaker.force_open()
            self.assertEqual(await self.breaker.get_state(), CircuitBreakerState.OPEN)

            # Test manual reset
            await self.breaker.reset()
            self.assertEqual(await self.breaker.get_state(), CircuitBreakerState.CLOSED)

        asyncio.run(test())

    def test_async_concurrent_operations(self):
        """Test concurrent async operations under circuit breaker protection."""

        async def test():
            async def concurrent_worker():
                async def operation():
                    await asyncio.sleep(0.01)  # Simulate work
                    return "success"

                for _ in range(10):
                    try:
                        result = await self.breaker.call(operation)
                        self.assertEqual(result, "success")
                    except CircuitBreakerOpenException:
                        # Expected if circuit opens
                        pass

            # Run multiple concurrent workers
            tasks = [concurrent_worker() for _ in range(3)]
            await asyncio.gather(*tasks)

            # All operations should have succeeded (circuit shouldn't open with successful ops)
            state = await self.breaker.get_state()
            self.assertEqual(state, CircuitBreakerState.CLOSED)

            stats = await self.breaker.get_stats()
            self.assertEqual(stats["total_successes"], 30)  # 3 workers * 10 operations

        asyncio.run(test())

    def test_async_custom_success_condition(self):
        """Test async circuit breaker with custom success condition."""

        async def test():
            def custom_success(result):
                return result == "expected_success"

            breaker = AsyncCircuitBreaker(
                name="custom_success_test",
                failure_threshold=2,
                success_condition=custom_success,
            )

            async def partial_success_func():
                return "unexpected_result"

            # This should be counted as failure due to custom condition
            try:
                result = await breaker.call(partial_success_func)
                # Should not reach here if success condition fails
                self.fail("Expected success condition to fail")
            except Exception as e:
                # Expected due to custom success condition
                pass

            # Circuit should eventually open
            for _ in range(2):
                try:
                    await breaker.call(partial_success_func)
                except Exception:
                    pass

            state = await breaker.get_state()
            self.assertEqual(state, CircuitBreakerState.OPEN)

        asyncio.run(test())


class TestFastAPICircuitBreakerFactories(unittest.TestCase):
    """Test FastAPI-specific circuit breaker factory functions."""

    def test_database_circuit_breaker_factory(self):
        """Test database circuit breaker factory."""

        async def test():
            breaker = await create_database_circuit_breaker("test_db")

            self.assertEqual(breaker.name, "test_db")
            self.assertEqual(breaker.failure_threshold, 5)
            self.assertEqual(breaker.recovery_timeout, 30.0)
            self.assertIn("OperationalError", breaker.expected_exceptions[0].__name__)

        asyncio.run(test())

    def test_api_circuit_breaker_factory(self):
        """Test API circuit breaker factory."""

        async def test():
            breaker = await create_api_circuit_breaker("test_api")

            self.assertEqual(breaker.name, "test_api")
            self.assertEqual(breaker.failure_threshold, 3)
            self.assertEqual(breaker.recovery_timeout, 60.0)

        asyncio.run(test())

    def test_redis_circuit_breaker_factory(self):
        """Test Redis circuit breaker factory."""

        async def test():
            breaker = await create_redis_circuit_breaker("test_redis")

            self.assertEqual(breaker.name, "test_redis")
            self.assertEqual(breaker.failure_threshold, 3)
            self.assertEqual(breaker.recovery_timeout, 15.0)

        asyncio.run(test())


class TestCircuitBreakerProtectionHelpers(unittest.TestCase):
    """Test circuit breaker protection helper functions."""

    def test_protected_database_operation_success(self):
        """Test protected database operation with success."""

        async def test():
            async def db_operation():
                return "database_result"

            result = await protected_database_operation(db_operation)
            self.assertEqual(result, "database_result")

        asyncio.run(test())

    def test_protected_database_operation_with_breaker(self):
        """Test protected database operation using existing circuit breaker."""

        async def test():
            # Create a circuit breaker first
            breaker = await create_database_circuit_breaker("protected_test")

            async def db_operation():
                return "protected_result"

            result = await protected_database_operation(db_operation, "protected_test")
            self.assertEqual(result, "protected_result")

        asyncio.run(test())

    def test_protected_api_call_success(self):
        """Test protected API call with success."""

        async def test():
            async def api_call():
                return {"status": "success"}

            result = await protected_api_call(api_call)
            self.assertEqual(result, {"status": "success"})

        asyncio.run(test())


class TestCircuitBreakerHealthIntegration(unittest.TestCase):
    """Test circuit breaker health check integration."""

    def test_circuit_breaker_health_check_empty(self):
        """Test health check with no circuit breakers."""

        async def test():
            result = await circuit_breaker_health_check()

            self.assertEqual(result["component"], "circuit_breakers")
            self.assertEqual(result["status"], "unknown")
            self.assertEqual(result["score"], 0.5)
            self.assertIn("No circuit breakers configured", result["message"])

        asyncio.run(test())

    def test_circuit_breaker_health_check_with_breakers(self):
        """Test health check with active circuit breakers."""

        async def test():
            # Create some circuit breakers
            await create_database_circuit_breaker("health_test_db")
            await create_api_circuit_breaker("health_test_api")

            result = await circuit_breaker_health_check()

            self.assertEqual(result["component"], "circuit_breakers")
            self.assertEqual(result["status"], "healthy")
            self.assertEqual(result["score"], 1.0)
            self.assertIn("All 2 circuit breakers healthy", result["message"])
            self.assertEqual(len(result["details"]["healthy_breakers"]), 2)

        asyncio.run(test())

    def test_circuit_breaker_health_check_mixed_states(self):
        """Test health check with mixed circuit breaker states."""

        async def test():
            # Create breakers
            healthy_breaker = await create_database_circuit_breaker(
                "mixed_test_healthy"
            )
            open_breaker = await create_api_circuit_breaker("mixed_test_open")

            # Force one to open
            await open_breaker.force_open()

            result = await circuit_breaker_health_check()

            self.assertEqual(result["status"], "unhealthy")
            self.assertLess(result["score"], 1.0)
            self.assertIn("1 circuit breaker(s) open", result["message"])
            self.assertEqual(len(result["details"]["open_breakers"]), 1)
            self.assertEqual(len(result["details"]["healthy_breakers"]), 1)

        asyncio.run(test())


class TestAsyncCircuitBreakerMetrics(unittest.TestCase):
    """Test circuit breaker metrics integration."""

    def setUp(self):
        """Set up test fixtures with monitoring."""
        self.breaker = AsyncCircuitBreaker(
            name="metrics_test", failure_threshold=2, recovery_timeout=0.5
        )

    def test_circuit_breaker_metrics_recording(self):
        """Test that circuit breaker records metrics when monitoring is available."""

        async def test():
            # Mock monitoring to be available
            self.breaker._monitoring_enabled = True

            async def success_func():
                return "success"

            async def failure_func():
                raise ValueError("failure")

            # Successful operation
            await self.breaker.call(success_func)

            # Failed operations to open circuit
            for _ in range(2):
                with self.assertRaises(ValueError):
                    await self.breaker.call(failure_func)

            # Check that circuit opened
            state = await self.breaker.get_state()
            self.assertEqual(state, CircuitBreakerState.OPEN)

            # Check stats
            stats = await self.breaker.get_stats()
            self.assertEqual(stats["total_successes"], 1)
            self.assertEqual(stats["total_failures"], 2)

        asyncio.run(test())


if __name__ == "__main__":
    unittest.main()
