"""
Circuit Breaker Pattern Implementation for FastAPI Applications

This module provides resilience patterns for external service calls and database
operations in FastAPI applications. Circuit breakers prevent cascading failures
by monitoring service health and automatically failing fast when services are
unhealthy.

Features:
- Automatic failure detection and recovery
- Configurable thresholds and timeouts
- Thread-safe state management
- FastAPI integration decorators
- Comprehensive monitoring and statistics
- Multiple circuit breaker configurations

Author: Full Stack FastAPI Development Team
License: MIT License
"""

import threading
import time
import logging
from typing import Dict, Any, Optional, Callable, Type, Union
from enum import Enum
from functools import wraps

logger = logging.getLogger(__name__)


class CircuitBreakerState(Enum):
    """Circuit breaker states."""

    CLOSED = "closed"      # Normal operation, requests pass through
    OPEN = "open"         # Circuit is open, requests fail fast
    HALF_OPEN = "half_open"  # Testing if service has recovered


class CircuitBreakerOpenException(Exception):
    """Exception raised when circuit breaker is open."""

    def __init__(self, name: str, message: str = None):
        self.name = name
        self.message = message or f"Circuit breaker '{name}' is OPEN"
        super().__init__(self.message)


class CircuitBreaker:
    """
    Circuit breaker implementation with configurable failure thresholds and recovery logic.

    The circuit breaker monitors service calls and automatically transitions between states:
    - CLOSED: Normal operation, all requests pass through
    - OPEN: Service is unhealthy, requests fail fast
    - HALF_OPEN: Testing service recovery with limited requests

    Features:
    - Thread-safe state management
    - Configurable failure and recovery thresholds
    - Automatic state transitions
    - Comprehensive statistics tracking
    - Custom exception handling
    """

    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        success_threshold: int = 3,
        monitoring_window: float = 300.0,
        expected_exception: Type[Exception] = Exception
    ):
        """
        Initialize circuit breaker.

        Args:
            name: Unique identifier for this circuit breaker
            failure_threshold: Number of failures before opening circuit
            recovery_timeout: Seconds to wait before attempting recovery
            success_threshold: Number of successes needed to close circuit from half-open
            monitoring_window: Time window for failure rate calculations
            expected_exception: Exception type to monitor (others are re-raised)
        """
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold
        self.monitoring_window = monitoring_window
        self.expected_exception = expected_exception

        self._lock = threading.RLock()
        self._state = CircuitBreakerState.CLOSED
        self._last_failure_time = 0
        self._consecutive_successes = 0
        self._consecutive_failures = 0

        # Statistics tracking
        self._total_requests = 0
        self._total_successes = 0
        self._total_failures = 0
        self._failure_history: list = []

        logger.info(
            f"Initialized CircuitBreaker '{name}' with failure_threshold={failure_threshold}, "
            f"recovery_timeout={recovery_timeout}s"
        )

    def call(self, func: Callable) -> Any:
        """
        Execute function through circuit breaker protection.

        Args:
            func: Function to execute

        Returns:
            Function result

        Raises:
            CircuitBreakerOpenException: If circuit is open
            Exception: Original function exception if not expected type
        """
        with self._lock:
            self._total_requests += 1

            if self._state == CircuitBreakerState.OPEN:
                if not self._should_attempt_reset():
                    raise CircuitBreakerOpenException(self.name)
                else:
                    self._state = CircuitBreakerState.HALF_OPEN
                    logger.info(f"CircuitBreaker '{self.name}' entering HALF_OPEN state")

            try:
                result = func()
                self._record_success()
                return result

            except self.expected_exception as e:
                self._record_failure()
                raise e

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt recovery."""
        return time.time() - self._last_failure_time >= self.recovery_timeout

    def _record_success(self) -> None:
        """Record successful call."""
        self._total_successes += 1
        self._consecutive_successes += 1
        self._consecutive_failures = 0

        # Clean old failure history
        self._clean_failure_history()

        if self._state == CircuitBreakerState.HALF_OPEN:
            if self._consecutive_successes >= self.success_threshold:
                self._state = CircuitBreakerState.CLOSED
                self._consecutive_successes = 0
                logger.info(f"CircuitBreaker '{self.name}' transitioned to CLOSED")

    def _record_failure(self) -> None:
        """Record failed call."""
        self._total_failures += 1
        self._consecutive_failures += 1
        self._consecutive_successes = 0
        self._last_failure_time = time.time()

        # Record failure in history
        self._failure_history.append(time.time())

        if self._state == CircuitBreakerState.CLOSED:
            if self._consecutive_failures >= self.failure_threshold:
                self._state = CircuitBreakerState.OPEN
                logger.warning(f"CircuitBreaker '{self.name}' transitioned to OPEN")

        elif self._state == CircuitBreakerState.HALF_OPEN:
            self._state = CircuitBreakerState.OPEN
            logger.warning(f"CircuitBreaker '{self.name}' reset to OPEN")

    def _clean_failure_history(self) -> None:
        """Clean old failure records outside monitoring window."""
        cutoff_time = time.time() - self.monitoring_window
        self._failure_history = [
            t for t in self._failure_history if t > cutoff_time
        ]

    def get_state(self) -> CircuitBreakerState:
        """Get current circuit breaker state."""
        with self._lock:
            return self._state

    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive circuit breaker statistics."""
        with self._lock:
            total = self._total_successes + self._total_failures
            success_rate = self._total_successes / total if total > 0 else 0.0
            failure_rate = self._total_failures / total if total > 0 else 0.0

            return {
                "name": self.name,
                "state": self._state.value,
                "total_requests": self._total_requests,
                "total_successes": self._total_successes,
                "total_failures": self._total_failures,
                "success_rate": success_rate,
                "failure_rate": failure_rate,
                "consecutive_successes": self._consecutive_successes,
                "consecutive_failures": self._consecutive_failures,
                "last_failure_time": self._last_failure_time,
                "time_since_last_failure": time.time() - self._last_failure_time,
                "failure_threshold": self.failure_threshold,
                "recovery_timeout": self.recovery_timeout,
                "success_threshold": self.success_threshold,
                "monitoring_window": self.monitoring_window,
            }


def circuit_breaker(
    name: str = None,
    failure_threshold: int = 5,
    recovery_timeout: float = 60.0,
    success_threshold: int = 3,
    monitoring_window: float = 300.0,
    expected_exception: Type[Exception] = Exception
) -> Callable:
    """
    Decorator to apply circuit breaker protection to functions.

    Args:
        name: Circuit breaker name (defaults to function name)
        failure_threshold: Number of failures before opening circuit
        recovery_timeout: Seconds to wait before attempting recovery
        success_threshold: Number of successes needed to close circuit
        monitoring_window: Time window for failure rate calculations
        expected_exception: Exception type to monitor

    Returns:
        Decorated function with circuit breaker protection
    """
    def decorator(func: Callable) -> Callable:
        breaker_name = name or f"{func.__module__}.{func.__qualname__}"
        breaker = CircuitBreaker(
            name=breaker_name,
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
            success_threshold=success_threshold,
            monitoring_window=monitoring_window,
            expected_exception=expected_exception
        )

        @wraps(func)
        def wrapper(*args, **kwargs):
            return breaker.call(lambda: func(*args, **kwargs))

        # Store breaker instance for inspection
        wrapper._circuit_breaker = breaker
        return wrapper

    return decorator


# Global registry of circuit breakers
_circuit_breakers: Dict[str, CircuitBreaker] = {}
_registry_lock = threading.RLock()


def get_circuit_breaker(name: str) -> Optional[CircuitBreaker]:
    """
    Get circuit breaker by name.

    Args:
        name: Circuit breaker name

    Returns:
        CircuitBreaker instance or None if not found
    """
    with _registry_lock:
        return _circuit_breakers.get(name)


def register_circuit_breaker(name: str, breaker: CircuitBreaker) -> None:
    """
    Register circuit breaker in global registry.

    Args:
        name: Circuit breaker name
        breaker: CircuitBreaker instance
    """
    with _registry_lock:
        _circuit_breakers[name] = breaker
        logger.info(f"Registered CircuitBreaker '{name}'")


def get_all_circuit_breakers() -> Dict[str, CircuitBreaker]:
    """Get all registered circuit breakers."""
    with _registry_lock:
        return dict(_circuit_breakers)


def create_database_circuit_breaker(name: str = "database") -> CircuitBreaker:
    """
    Create circuit breaker optimized for database operations.

    Args:
        name: Circuit breaker name

    Returns:
        Configured CircuitBreaker for database operations
    """
    breaker = CircuitBreaker(
        name=name,
        failure_threshold=3,  # Open after 3 consecutive failures
        recovery_timeout=30.0,  # Wait 30 seconds before testing
        success_threshold=2,  # Need 2 successes to close
        monitoring_window=300.0,  # 5 minute monitoring window
        expected_exception=Exception  # Catch all database exceptions
    )

    register_circuit_breaker(name, breaker)
    return breaker


def create_api_circuit_breaker(name: str = "external_api") -> CircuitBreaker:
    """
    Create circuit breaker optimized for external API calls.

    Args:
        name: Circuit breaker name

    Returns:
        Configured CircuitBreaker for API operations
    """
    breaker = CircuitBreaker(
        name=name,
        failure_threshold=5,  # Open after 5 failures
        recovery_timeout=60.0,  # Wait 1 minute before testing
        success_threshold=3,  # Need 3 successes to close
        monitoring_window=600.0,  # 10 minute monitoring window
        expected_exception=Exception  # Catch HTTP and network exceptions
    )

    register_circuit_breaker(name, breaker)
    return breaker


def create_external_service_circuit_breaker(
    name: str,
    failure_threshold: int = 3,
    recovery_timeout: float = 120.0
) -> CircuitBreaker:
    """
    Create circuit breaker for external service calls.

    Args:
        name: Circuit breaker name
        failure_threshold: Number of failures before opening
        recovery_timeout: Recovery timeout in seconds

    Returns:
        Configured CircuitBreaker for external services
    """
    breaker = CircuitBreaker(
        name=name,
        failure_threshold=failure_threshold,
        recovery_timeout=recovery_timeout,
        success_threshold=2,
        monitoring_window=900.0,  # 15 minute monitoring window
        expected_exception=Exception
    )

    register_circuit_breaker(name, breaker)
    return breaker


def circuit_breaker_health_check(breaker: CircuitBreaker) -> Dict[str, Any]:
    """
    Health check function for circuit breaker status.

    Args:
        breaker: CircuitBreaker to check

    Returns:
        Health check result
    """
    from .metrics import HealthStatus

    stats = breaker.get_stats()
    state = breaker.get_state()

    # Determine health based on state and recent failure rate
    if state == CircuitBreakerState.CLOSED:
        score = 0.9 if stats["failure_rate"] < 0.1 else 0.7
        status = HealthStatus.HEALTHY if score >= 0.8 else HealthStatus.DEGRADED
        message = f"Circuit breaker closed, failure rate: {stats['failure_rate']:.2%}"
    elif state == CircuitBreakerState.HALF_OPEN:
        score = 0.5
        status = HealthStatus.DEGRADED
        message = "Circuit breaker testing recovery"
    else:  # OPEN
        score = 0.0
        status = HealthStatus.UNHEALTHY
        message = f"Circuit breaker open, last failure {stats['time_since_last_failure']:.1f}s ago"

    return {
        "component": f"circuit_breaker_{breaker.name}",
        "status": status.value,
        "score": score,
        "message": message,
        "timestamp": time.time(),
        "details": {
            "state": state.value,
            "failure_rate": stats["failure_rate"],
            "success_rate": stats["success_rate"],
            "total_requests": stats["total_requests"],
            "consecutive_failures": stats["consecutive_failures"],
            "time_since_last_failure": stats["time_since_last_failure"]
        }
    }


logger.info("Circuit breaker system initialized and ready")