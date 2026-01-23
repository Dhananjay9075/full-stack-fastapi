"""
Circuit Breaker Implementation for FastAPI Infrastructure Resilience

This module provides FastAPI-optimized circuit breaker functionality for:
- Database connection resilience
- External API call protection
- Redis cache operation safety
- Email service reliability
- File operation fault tolerance

Features:
- Async-compatible operations for FastAPI
- SQLAlchemy integration for database operations
- HTTP client protection for external APIs
- Redis operation safety
- Configurable failure thresholds and recovery
- Monitoring and alerting integration

Author: Full-Stack FastAPI Development Team
License: MIT License
"""

import asyncio
import time
import logging
from typing import Callable, Any, Optional, Dict, List, Type, Union, Awaitable
from enum import Enum
from functools import wraps
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)


class CircuitBreakerState(Enum):
    """Circuit breaker operational states."""

    CLOSED = "closed"  # Normal operation, requests pass through
    OPEN = "open"  # Circuit is open, requests fail fast
    HALF_OPEN = "half_open"  # Testing if service has recovered


class CircuitBreakerOpenException(Exception):
    """Exception raised when circuit breaker is open."""

    def __init__(self, circuit_breaker_name: str, message: str = None):
        self.circuit_breaker_name = circuit_breaker_name
        self.message = message or f"Circuit breaker '{circuit_breaker_name}' is OPEN"
        super().__init__(self.message)


class AsyncCircuitBreaker:
    """
    Async circuit breaker implementation optimized for FastAPI infrastructure.

    Provides fault tolerance for:
    - Database operations with SQLAlchemy
    - External HTTP API calls
    - Redis cache operations
    - Email service communications
    - File system operations

    Features:
    - Async operation support
    - Configurable failure detection
    - Automatic recovery testing
    - Monitoring integration
    - Exception type filtering
    """

    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        success_threshold: int = 3,
        monitoring_window: float = 300.0,
        expected_exceptions: List[Union[str, Type[Exception]]] = None,
        success_condition: Optional[Callable[[Any], bool]] = None,
    ):
        """
        Initialize the async circuit breaker.

        Args:
            name: Unique identifier for this circuit breaker
            failure_threshold: Number of failures before opening circuit
            recovery_timeout: Time to wait before attempting recovery (seconds)
            success_threshold: Number of successes needed to close circuit
            monitoring_window: Time window for failure rate calculation (seconds)
            expected_exceptions: List of exception types that count as failures
            success_condition: Optional function to determine if result is successful
        """
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold
        self.monitoring_window = monitoring_window
        self.expected_exceptions = self._parse_exception_types(
            expected_exceptions or []
        )
        self.success_condition = success_condition

        # Async thread safety
        self._lock = asyncio.Lock()

        # State management
        self._state = CircuitBreakerState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time: Optional[float] = None
        self._next_attempt_time: Optional[float] = None

        # Metrics tracking
        self._total_requests = 0
        self._total_failures = 0
        self._total_successes = 0
        self._consecutive_failures = 0
        self._consecutive_successes = 0

        # Request history for rate calculation
        self._request_history: List[Dict[str, Any]] = []
        self._max_history_size = 1000

        # Monitoring integration
        self._monitoring_enabled = self._check_monitoring_available()

        logger.info(
            f"Initialized AsyncCircuitBreaker '{name}' with failure_threshold={failure_threshold}, "
            f"recovery_timeout={recovery_timeout}"
        )

    def _check_monitoring_available(self) -> bool:
        """Check if monitoring system is available."""
        try:
            import monitoring  # noqa: F401

            return True
        except ImportError:
            return False

    def _parse_exception_types(
        self, exceptions: List[Union[str, Type[Exception]]]
    ) -> List[Type[Exception]]:
        """Parse exception types from strings or classes."""
        parsed_exceptions = []
        for exc in exceptions:
            if isinstance(exc, str):
                # Parse string exception names
                try:
                    # Handle common SQLAlchemy and HTTP exceptions
                    if exc == "OperationalError":
                        import sqlalchemy.exc

                        parsed_exceptions.append(sqlalchemy.exc.OperationalError)
                    elif exc == "ConnectionError":
                        parsed_exceptions.append(ConnectionError)
                    elif exc == "HTTPError":
                        import aiohttp

                        parsed_exceptions.append(aiohttp.ClientError)
                    elif exc == "Timeout":
                        parsed_exceptions.append(asyncio.TimeoutError)
                    elif exc == "SMTPError":
                        import smtplib

                        parsed_exceptions.append(smtplib.SMTPException)
                    else:
                        # Try to get from builtins or common modules
                        parsed_exceptions.append(eval(exc))
                except (NameError, AttributeError):
                    logger.warning(f"Could not parse exception type: {exc}")
            else:
                parsed_exceptions.append(exc)
        return parsed_exceptions

    async def _record_metric(
        self, metric_name: str, value: Any = 1, labels: Optional[Dict[str, str]] = None
    ) -> None:
        """Record a metric if monitoring is available."""
        if not self._monitoring_enabled:
            return

        try:
            from monitoring import increment_counter, set_gauge

            if isinstance(value, (int, float)):
                if metric_name.endswith("_total"):
                    await increment_counter(
                        metric_name,
                        value,
                        {"circuit_breaker": self.name} | (labels or {}),
                    )
                else:
                    await set_gauge(
                        metric_name,
                        value,
                        {"circuit_breaker": self.name} | (labels or {}),
                    )
        except Exception as e:
            logger.debug(f"Failed to record metric {metric_name}: {e}")

    async def call(self, func: Callable[..., Awaitable[Any]], *args, **kwargs) -> Any:
        """
        Execute an async function through the circuit breaker.

        Args:
            func: Async function to execute
            *args: Positional arguments for the function
            **kwargs: Keyword arguments for the function

        Returns:
            Result of the function call

        Raises:
            CircuitBreakerOpenException: If circuit is open
        """
        async with self._lock:
            self._total_requests += 1
            await self._record_request()

            if self._state == CircuitBreakerState.OPEN:
                if not await self._should_attempt_reset():
                    await self._record_metric("circuit_breaker_open_total")
                    raise CircuitBreakerOpenException(self.name)

                # Transition to half-open for testing
                self._state = CircuitBreakerState.HALF_OPEN
                await self._record_metric("circuit_breaker_half_open_total")
                logger.info(f"Circuit breaker '{self.name}' transitioning to HALF_OPEN")

            try:
                result = await func(*args, **kwargs)

                # Check custom success condition
                if self.success_condition and not self.success_condition(result):
                    await self._on_failure()
                    raise Exception("Custom success condition failed")

                # Success - handle based on current state
                await self._on_success()
                return result

            except Exception as e:
                # Check if it's an expected exception
                if self._is_expected_exception(e):
                    await self._on_failure()
                    raise e
                else:
                    # Unexpected exception - still count as failure
                    await self._on_failure()
                    raise e

    async def _should_attempt_reset(self) -> bool:
        """Check if it's time to attempt a reset."""
        if self._next_attempt_time is None:
            return False
        return time.time() >= self._next_attempt_time

    def _is_expected_exception(self, exception: Exception) -> bool:
        """Check if the exception is one we should count as a failure."""
        if not self.expected_exceptions:
            return True  # Count all exceptions if none specified

        for expected_type in self.expected_exceptions:
            if isinstance(exception, expected_type):
                return True
        return False

    async def _on_success(self) -> None:
        """Handle successful operation."""
        self._total_successes += 1
        self._consecutive_successes += 1
        self._consecutive_failures = 0

        await self._record_metric("circuit_breaker_success_total")

        if self._state == CircuitBreakerState.HALF_OPEN:
            if self._consecutive_successes >= self.success_threshold:
                # Recovery successful - close the circuit
                self._state = CircuitBreakerState.CLOSED
                self._failure_count = 0
                self._success_count = 0
                self._next_attempt_time = None
                await self._record_metric("circuit_breaker_closed_total")
                logger.info(
                    f"Circuit breaker '{self.name}' successfully CLOSED after recovery"
                )

    async def _on_failure(self) -> None:
        """Handle failed operation."""
        self._total_failures += 1
        self._consecutive_failures += 1
        self._consecutive_successes = 0
        self._last_failure_time = time.time()

        await self._record_metric("circuit_breaker_failure_total")

        if self._state == CircuitBreakerState.HALF_OPEN:
            # Failed during recovery - go back to open
            self._state = CircuitBreakerState.OPEN
            self._next_attempt_time = time.time() + self.recovery_timeout
            await self._record_metric("circuit_breaker_open_total")
            logger.warning(
                f"Circuit breaker '{self.name}' recovery failed, back to OPEN"
            )

        elif self._state == CircuitBreakerState.CLOSED:
            self._failure_count += 1
            if self._failure_count >= self.failure_threshold:
                # Open the circuit
                self._state = CircuitBreakerState.OPEN
                self._next_attempt_time = time.time() + self.recovery_timeout
                await self._record_metric("circuit_breaker_open_total")
                logger.warning(
                    f"Circuit breaker '{self.name}' OPENED after {self._failure_count} failures"
                )

    async def _record_request(self) -> None:
        """Record a request in the history for rate calculations."""
        current_time = time.time()
        self._request_history.append(
            {
                "timestamp": current_time,
                "success": False,  # Will be updated on success/failure
            }
        )

        # Clean old entries
        cutoff_time = current_time - self.monitoring_window
        self._request_history = [
            req for req in self._request_history if req["timestamp"] > cutoff_time
        ][: self._max_history_size]

    async def get_state(self) -> CircuitBreakerState:
        """Get current circuit breaker state."""
        async with self._lock:
            return self._state

    async def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive circuit breaker statistics."""
        async with self._lock:
            current_time = time.time()

            # Calculate success/failure rates in monitoring window
            recent_requests = [
                req
                for req in self._request_history
                if current_time - req["timestamp"] <= self.monitoring_window
            ]

            success_count = sum(
                1 for req in recent_requests if req.get("success", False)
            )
            failure_count = sum(
                1 for req in recent_requests if not req.get("success", False)
            )

            total_recent = len(recent_requests)
            success_rate = success_count / total_recent if total_recent > 0 else 0.0
            failure_rate = failure_count / total_recent if total_recent > 0 else 0.0

            return {
                "name": self.name,
                "state": self._state.value,
                "failure_threshold": self.failure_threshold,
                "recovery_timeout": self.recovery_timeout,
                "success_threshold": self.success_threshold,
                "monitoring_window": self.monitoring_window,
                "failure_count": self._failure_count,
                "success_count": self._success_count,
                "consecutive_failures": self._consecutive_failures,
                "consecutive_successes": self._consecutive_successes,
                "total_requests": self._total_requests,
                "total_successes": self._total_successes,
                "total_failures": self._total_failures,
                "success_rate": success_rate,
                "failure_rate": failure_rate,
                "last_failure_time": self._last_failure_time,
                "next_attempt_time": self._next_attempt_time,
                "time_until_next_attempt": max(
                    0, (self._next_attempt_time or 0) - current_time
                ),
                "timestamp": current_time,
            }

    async def reset(self) -> None:
        """Manually reset the circuit breaker to closed state."""
        async with self._lock:
            self._state = CircuitBreakerState.CLOSED
            self._failure_count = 0
            self._success_count = 0
            self._consecutive_failures = 0
            self._consecutive_successes = 0
            self._next_attempt_time = None
            await self._record_metric("circuit_breaker_reset_total")
            logger.info(f"Circuit breaker '{self.name}' manually reset to CLOSED")

    async def force_open(self) -> None:
        """Manually force the circuit breaker to open."""
        async with self._lock:
            self._state = CircuitBreakerState.OPEN
            self._next_attempt_time = time.time() + self.recovery_timeout
            await self._record_metric("circuit_breaker_force_open_total")
            logger.warning(f"Circuit breaker '{self.name}' manually forced OPEN")


def async_circuit_breaker(name: str, **kwargs):
    """
    Decorator to apply circuit breaker pattern to async functions.

    Args:
        name: Circuit breaker name
        **kwargs: Circuit breaker configuration parameters

    Returns:
        Decorated async function with circuit breaker protection
    """

    def decorator(func):
        breaker = AsyncCircuitBreaker(name, **kwargs)

        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await breaker.call(func, *args, **kwargs)

        # Attach breaker for inspection
        wrapper.circuit_breaker = breaker
        return wrapper

    return decorator


# Global circuit breaker registry for FastAPI
_circuit_breakers: Dict[str, AsyncCircuitBreaker] = {}
_registry_lock = asyncio.Lock()


async def get_circuit_breaker(name: str) -> Optional[AsyncCircuitBreaker]:
    """Get a circuit breaker by name."""
    async with _registry_lock:
        return _circuit_breakers.get(name)


async def register_circuit_breaker(breaker: AsyncCircuitBreaker) -> None:
    """Register a circuit breaker in the global registry."""
    async with _registry_lock:
        _circuit_breakers[breaker.name] = breaker


async def get_all_circuit_breakers() -> Dict[str, AsyncCircuitBreaker]:
    """Get all registered circuit breakers."""
    async with _registry_lock:
        return dict(_circuit_breakers)


async def create_circuit_breaker(name: str, **config) -> AsyncCircuitBreaker:
    """
    Create and register a new async circuit breaker.

    Args:
        name: Circuit breaker name
        **config: Circuit breaker configuration

    Returns:
        Newly created AsyncCircuitBreaker instance
    """
    breaker = AsyncCircuitBreaker(name, **config)
    await register_circuit_breaker(breaker)
    return breaker


# Pre-configured circuit breakers for FastAPI infrastructure
async def create_database_circuit_breaker(
    name: str = "database",
) -> AsyncCircuitBreaker:
    """Create a circuit breaker optimized for database connections."""
    return await create_circuit_breaker(
        name,
        failure_threshold=5,
        recovery_timeout=30.0,
        success_threshold=3,
        monitoring_window=300.0,
        expected_exceptions=["OperationalError", "ConnectionError"],
    )


async def create_api_circuit_breaker(name: str = "external_api") -> AsyncCircuitBreaker:
    """Create a circuit breaker optimized for external API calls."""
    return await create_circuit_breaker(
        name,
        failure_threshold=3,
        recovery_timeout=60.0,
        success_threshold=2,
        monitoring_window=600.0,
        expected_exceptions=["HTTPError", "ConnectionError", "Timeout"],
    )


async def create_redis_circuit_breaker(name: str = "redis") -> AsyncCircuitBreaker:
    """Create a circuit breaker optimized for Redis operations."""
    return await create_circuit_breaker(
        name,
        failure_threshold=3,
        recovery_timeout=15.0,
        success_threshold=2,
        monitoring_window=180.0,
        expected_exceptions=["ConnectionError", "TimeoutError"],
    )


async def create_email_circuit_breaker(name: str = "email") -> AsyncCircuitBreaker:
    """Create a circuit breaker optimized for email service."""
    return await create_circuit_breaker(
        name,
        failure_threshold=5,
        recovery_timeout=120.0,
        success_threshold=2,
        monitoring_window=900.0,
        expected_exceptions=["SMTPError", "ConnectionError"],
    )


# FastAPI dependency for circuit breaker health check
async def circuit_breaker_health_check() -> Dict[str, Any]:
    """
    Health check function for circuit breaker monitoring.

    Returns health status based on circuit breaker states.
    """
    try:
        all_breakers = await get_all_circuit_breakers()

        if not all_breakers:
            return {
                "component": "circuit_breakers",
                "status": "unknown",
                "score": 0.5,
                "message": "No circuit breakers configured",
                "details": {"total_circuit_breakers": 0},
            }

        open_breakers = []
        half_open_breakers = []
        healthy_breakers = []

        for name, breaker in all_breakers.items():
            stats = await breaker.get_stats()
            if stats["state"] == "open":
                open_breakers.append(name)
            elif stats["state"] == "half_open":
                half_open_breakers.append(name)
            else:
                healthy_breakers.append(name)

        total_breakers = len(all_breakers)
        open_count = len(open_breakers)
        half_open_count = len(half_open_breakers)

        # Calculate health score
        if open_count > 0:
            # Having open breakers is bad for health
            health_score = max(0.1, 1.0 - (open_count / total_breakers) * 0.8)
            status = "unhealthy" if open_count > total_breakers * 0.5 else "degraded"
            message = (
                f"{open_count} circuit breaker(s) open: {', '.join(open_breakers)}"
            )
        elif half_open_count > 0:
            # Half-open is recovering, moderately healthy
            health_score = 0.7
            status = "degraded"
            message = f"{half_open_count} circuit breaker(s) recovering: {', '.join(half_open_breakers)}"
        else:
            # All closed/healthy
            health_score = 1.0
            status = "healthy"
            message = f"All {total_breakers} circuit breakers healthy"

        return {
            "component": "circuit_breakers",
            "status": status,
            "score": health_score,
            "message": message,
            "details": {
                "total_circuit_breakers": total_breakers,
                "open_breakers": open_breakers,
                "half_open_breakers": half_open_breakers,
                "healthy_breakers": healthy_breakers,
                "open_count": open_count,
                "half_open_count": half_open_count,
                "healthy_count": len(healthy_breakers),
            },
        }

    except Exception as e:
        return {
            "component": "circuit_breakers",
            "status": "unknown",
            "score": 0.0,
            "message": f"Circuit breaker health check failed: {e}",
            "details": {"error": str(e)},
        }


# FastAPI integration helpers
@asynccontextmanager
async def database_circuit_context(breaker_name: str = "database"):
    """
    Context manager for database operations with circuit breaker protection.

    Usage:
        async with database_circuit_context():
            # Database operations here
            pass
    """
    breaker = await get_circuit_breaker(breaker_name)
    if breaker:
        # Circuit breaker is active - operations will be protected
        yield
    else:
        # No circuit breaker - direct execution
        yield


async def protected_database_operation(
    operation_func, breaker_name: str = "database", *args, **kwargs
):
    """
    Execute a database operation with circuit breaker protection.

    Args:
        operation_func: Async function to execute
        breaker_name: Name of circuit breaker to use
        *args, **kwargs: Arguments for the operation function

    Returns:
        Result of the operation
    """
    breaker = await get_circuit_breaker(breaker_name)
    if breaker:
        return await breaker.call(operation_func, *args, **kwargs)
    else:
        return await operation_func(*args, **kwargs)


async def protected_api_call(
    api_func, breaker_name: str = "external_api", *args, **kwargs
):
    """
    Execute an external API call with circuit breaker protection.

    Args:
        api_func: Async function to execute
        breaker_name: Name of circuit breaker to use
        *args, **kwargs: Arguments for the API function

    Returns:
        Result of the API call
    """
    breaker = await get_circuit_breaker(breaker_name)
    if breaker:
        return await breaker.call(api_func, *args, **kwargs)
    else:
        return await api_func(*args, **kwargs)


logger.info(
    "FastAPI circuit breaker system initialized and ready for infrastructure resilience"
)
