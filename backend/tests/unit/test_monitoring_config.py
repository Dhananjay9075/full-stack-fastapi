"""
Unit Tests for FastAPI Monitoring Configuration System

Tests cover:
- FastAPI-specific alert rule configurations
- Health check parameter validation
- Performance threshold settings
- Circuit breaker configuration for FastAPI services
- Predefined alert rule filtering and validation

Test Count: 10+ individual test methods
Coverage Areas: Configuration validation, FastAPI-specific rules, integration testing
"""

import unittest

from app.monitoring.config import (
    FastAPIMetricsConfig,
    FASTAPI_ALERT_RULES,
    get_api_alerts,
    get_database_alerts,
    get_security_alerts,
    get_performance_alerts,
    get_resource_alerts,
    create_fastapi_alert_rule,
)
from app.monitoring.metrics import AlertSeverity


class TestFastAPIMetricsConfig(unittest.TestCase):
    """Test cases for FastAPIMetricsConfig functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = FastAPIMetricsConfig()

    def test_fastapi_config_initialization(self):
        """Test FastAPI config initialization."""
        self.assertIsInstance(self.config, FastAPIMetricsConfig)

        # Check that all expected config sections exist
        rules = self.config.get_alert_rules()
        self.assertIsInstance(rules, list)
        self.assertGreater(len(rules), 0)

    def test_fastapi_alert_rules_structure(self):
        """Test FastAPI alert rules have proper structure."""
        rules = self.config.get_alert_rules()

        for rule in rules:
            # Check required fields
            self.assertTrue(hasattr(rule, "name"))
            self.assertTrue(hasattr(rule, "description"))
            self.assertTrue(hasattr(rule, "metric_name"))
            self.assertTrue(hasattr(rule, "condition"))
            self.assertTrue(hasattr(rule, "severity"))
            self.assertTrue(hasattr(rule, "cooldown_seconds"))
            self.assertTrue(hasattr(rule, "enabled"))
            self.assertTrue(hasattr(rule, "labels"))

            # Check severity is valid
            self.assertIsInstance(rule.severity, AlertSeverity)

            # Check labels structure
            self.assertIn("component", rule.labels)
            self.assertIn("type", rule.labels)

    def test_fastapi_health_check_config(self):
        """Test FastAPI health check configurations."""
        db_config = self.config.get_health_check_config("database")
        self.assertIsInstance(db_config, dict)

        api_config = self.config.get_health_check_config("api_server")
        self.assertIsInstance(api_config, dict)

        redis_config = self.config.get_health_check_config("redis_cache")
        self.assertIsInstance(redis_config, dict)

        # Non-existent component should return empty dict
        nonexistent = self.config.get_health_check_config("nonexistent")
        self.assertEqual(nonexistent, {})

    def test_fastapi_performance_thresholds(self):
        """Test FastAPI performance threshold configurations."""
        http_thresholds = self.config.get_performance_thresholds("http_response_time")
        self.assertIsInstance(http_thresholds, dict)

        db_thresholds = self.config.get_performance_thresholds("database_query_time")
        self.assertIsInstance(db_thresholds, dict)

        # Check for expected threshold keys
        if http_thresholds:
            expected_keys = ["p50_max", "p95_max", "p99_max"]
            for key in expected_keys:
                self.assertIn(key, http_thresholds)

    def test_fastapi_circuit_breaker_config(self):
        """Test FastAPI circuit breaker configurations."""
        db_cb_config = self.config.get_circuit_breaker_config("database")
        self.assertIsInstance(db_cb_config, dict)

        api_cb_config = self.config.get_circuit_breaker_config("external_apis")
        self.assertIsInstance(api_cb_config, dict)

        # Check for expected circuit breaker keys
        if db_cb_config:
            expected_keys = [
                "failure_threshold",
                "recovery_timeout",
                "success_threshold",
            ]
            for key in expected_keys:
                self.assertIn(key, db_cb_config)

    def test_fastapi_monitoring_settings(self):
        """Test FastAPI monitoring settings."""
        settings = self.config.get_monitoring_settings()
        self.assertIsInstance(settings, dict)

        # Check for FastAPI-specific settings
        fastapi_keys = [
            "track_request_headers",
            "track_request_body_size",
            "track_background_tasks",
        ]
        for key in fastapi_keys:
            self.assertIn(key, settings)


class TestFastAPIAlertRuleFilters(unittest.TestCase):
    """Test FastAPI-specific alert rule filtering functions."""

    def test_api_alerts_filter(self):
        """Test filtering API-related alerts."""
        api_alerts = get_api_alerts()
        self.assertIsInstance(api_alerts, list)

        for alert in api_alerts:
            self.assertEqual(alert.labels.get("component"), "api")

        # Should include success rate, error rate, and performance alerts
        alert_names = [alert.name for alert in api_alerts]
        self.assertTrue(any("success_rate" in name for name in alert_names))
        self.assertTrue(any("error_rate" in name for name in alert_names))

    def test_database_alerts_filter(self):
        """Test filtering database-related alerts."""
        db_alerts = get_database_alerts()
        self.assertIsInstance(db_alerts, list)

        for alert in db_alerts:
            self.assertEqual(alert.labels.get("component"), "database")

        # Should include query performance and connection pool alerts
        alert_names = [alert.name for alert in db_alerts]
        self.assertTrue(any("query_time" in name for name in alert_names))
        self.assertTrue(any("connection_pool" in name for name in alert_names))

    def test_security_alerts_filter(self):
        """Test filtering security-related alerts."""
        security_alerts = get_security_alerts()
        self.assertIsInstance(security_alerts, list)

        for alert in security_alerts:
            # Security alerts can be from auth component or have security type
            self.assertTrue(
                alert.labels.get("component") == "auth"
                or alert.labels.get("type") == "security"
            )

    def test_performance_alerts_filter(self):
        """Test filtering performance-related alerts."""
        perf_alerts = get_performance_alerts()
        self.assertIsInstance(perf_alerts, list)

        for alert in perf_alerts:
            self.assertEqual(alert.labels.get("type"), "performance")

    def test_resource_alerts_filter(self):
        """Test filtering resource-related alerts."""
        resource_alerts = get_resource_alerts()
        self.assertIsInstance(resource_alerts, list)

        for alert in resource_alerts:
            self.assertEqual(alert.labels.get("type"), "resources")

        # Should include memory and CPU alerts
        alert_names = [alert.name for alert in resource_alerts]
        self.assertTrue(any("memory" in name for name in alert_names))
        self.assertTrue(any("cpu" in name for name in alert_names))


class TestFastAPICustomAlertRuleCreation(unittest.TestCase):
    """Test custom FastAPI alert rule creation."""

    def test_create_fastapi_alert_rule_basic(self):
        """Test creating basic FastAPI alert rules."""
        rule = create_fastapi_alert_rule(
            name="custom_fastapi_rule",
            description="Custom FastAPI alert",
            metric_name="custom_metric",
            condition="value > 100",
            severity=AlertSeverity.WARNING,
            component="custom",
            alert_type="performance",
        )

        self.assertEqual(rule.name, "custom_fastapi_rule")
        self.assertEqual(rule.description, "Custom FastAPI alert")
        self.assertEqual(rule.metric_name, "custom_metric")
        self.assertEqual(rule.condition, "value > 100")
        self.assertEqual(rule.severity, AlertSeverity.WARNING)
        self.assertEqual(rule.cooldown_seconds, 300)  # Default
        self.assertEqual(rule.labels["component"], "custom")
        self.assertEqual(rule.labels["type"], "performance")

    def test_create_fastapi_alert_rule_custom_cooldown(self):
        """Test creating FastAPI alert rules with custom cooldown."""
        rule = create_fastapi_alert_rule(
            name="custom_cooldown_rule",
            description="Custom cooldown alert",
            metric_name="response_time",
            condition="value > 5.0",
            severity=AlertSeverity.CRITICAL,
            cooldown_seconds=600,
            component="api",
            alert_type="performance",
        )

        self.assertEqual(rule.cooldown_seconds, 600)
        self.assertEqual(rule.severity, AlertSeverity.CRITICAL)
        self.assertEqual(rule.labels["component"], "api")

    def test_create_fastapi_alert_rule_all_severities(self):
        """Test creating alert rules with all severity levels."""
        severities = [
            AlertSeverity.INFO,
            AlertSeverity.WARNING,
            AlertSeverity.ERROR,
            AlertSeverity.CRITICAL,
        ]

        for severity in severities:
            rule = create_fastapi_alert_rule(
                name=f"test_{severity.value}",
                description=f"Test {severity.value} alert",
                metric_name="test_metric",
                condition="value > 0",
                severity=severity,
            )
            self.assertEqual(rule.severity, severity)
            self.assertEqual(rule.labels["component"], "fastapi")  # Default
            self.assertEqual(rule.labels["type"], "custom")  # Default


class TestFastAPIAlertRulesContent(unittest.TestCase):
    """Test the actual content and logic of FastAPI alert rules."""

    def test_predefined_alert_rules_count(self):
        """Test that we have a reasonable number of predefined rules."""
        self.assertGreater(len(FASTAPI_ALERT_RULES), 10)
        self.assertLess(len(FASTAPI_ALERT_RULES), 50)  # Reasonable upper bound

    def test_api_success_rate_alert_logic(self):
        """Test API success rate alert logic."""
        success_rate_rule = None
        for rule in FASTAPI_ALERT_RULES:
            if "api_success_rate_low" in rule.name:
                success_rate_rule = rule
                break

        self.assertIsNotNone(success_rate_rule)
        self.assertEqual(success_rate_rule.metric_name, "http_responses_2xx")
        self.assertEqual(success_rate_rule.severity, AlertSeverity.WARNING)
        self.assertIn("success rate below", success_rate_rule.description.lower())

    def test_database_performance_alert_logic(self):
        """Test database performance alert logic."""
        db_perf_rule = None
        for rule in FASTAPI_ALERT_RULES:
            if "db_query_time_high" in rule.name:
                db_perf_rule = rule
                break

        self.assertIsNotNone(db_perf_rule)
        self.assertEqual(db_perf_rule.metric_name, "db_query_duration")
        self.assertEqual(db_perf_rule.severity, AlertSeverity.WARNING)
        self.assertIn("query time", db_perf_rule.description.lower())

    def test_memory_usage_alert_logic(self):
        """Test memory usage alert logic."""
        memory_rule = None
        for rule in FASTAPI_ALERT_RULES:
            if "memory_usage_high" in rule.name:
                memory_rule = rule
                break

        self.assertIsNotNone(memory_rule)
        self.assertEqual(memory_rule.metric_name, "memory_usage_percent")
        self.assertEqual(memory_rule.severity, AlertSeverity.WARNING)
        self.assertIn("memory usage", memory_rule.description.lower())

    def test_authentication_failure_alert_logic(self):
        """Test authentication failure alert logic."""
        auth_rule = None
        for rule in FASTAPI_ALERT_RULES:
            if "auth_failure_rate_high" in rule.name:
                auth_rule = rule
                break

        self.assertIsNotNone(auth_rule)
        self.assertEqual(auth_rule.metric_name, "auth_failures_total")
        self.assertEqual(auth_rule.severity, AlertSeverity.WARNING)
        self.assertIn("authentication failure", auth_rule.description.lower())


class TestFastAPIHealthCheckConfigurations(unittest.TestCase):
    """Test FastAPI health check configuration details."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = FastAPIMetricsConfig()

    def test_database_health_check_config(self):
        """Test database health check configuration details."""
        db_config = self.config.get_health_check_config("database")

        # Should have expected keys
        expected_keys = ["connection_timeout", "query_timeout", "pool_check", "weight"]
        for key in expected_keys:
            self.assertIn(key, db_config)

        # Weight should be high for critical component
        self.assertGreaterEqual(db_config.get("weight", 0), 0.8)

    def test_api_server_health_check_config(self):
        """Test API server health check configuration."""
        api_config = self.config.get_health_check_config("api_server")

        expected_keys = ["endpoint", "timeout", "interval", "weight"]
        for key in expected_keys:
            self.assertIn(key, api_config)

        # Should have health endpoint
        self.assertEqual(api_config.get("endpoint"), "/health")

    def test_redis_cache_health_check_config(self):
        """Test Redis cache health check configuration."""
        redis_config = self.config.get_health_check_config("redis_cache")

        expected_keys = ["connection_timeout", "ping_interval", "weight"]
        for key in expected_keys:
            self.assertIn(key, redis_config)

        # Should have reasonable ping interval
        ping_interval = redis_config.get("ping_interval", 0)
        self.assertGreater(ping_interval, 0)
        self.assertLessEqual(ping_interval, 300)  # 5 minutes max


class TestFastAPIPerformanceThresholds(unittest.TestCase):
    """Test FastAPI performance threshold configurations."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = FastAPIMetricsConfig()

    def test_http_response_time_thresholds(self):
        """Test HTTP response time performance thresholds."""
        http_thresholds = self.config.get_performance_thresholds("http_response_time")

        # Should have percentile thresholds
        expected_percentiles = ["p50_max", "p95_max", "p99_max"]
        for percentile in expected_percentiles:
            self.assertIn(percentile, http_thresholds)

        # P95 should be higher than P50
        self.assertGreater(http_thresholds["p95_max"], http_thresholds["p50_max"])
        self.assertGreater(http_thresholds["p99_max"], http_thresholds["p95_max"])

    def test_database_query_time_thresholds(self):
        """Test database query time performance thresholds."""
        db_thresholds = self.config.get_performance_thresholds("database_query_time")

        expected_percentiles = ["p50_max", "p95_max", "p99_max"]
        for percentile in expected_percentiles:
            self.assertIn(percentile, db_thresholds)

        # Database queries should have reasonable thresholds (milliseconds)
        self.assertGreater(db_thresholds["p95_max"], 0)
        self.assertLess(db_thresholds["p95_max"], 10000)  # Less than 10 seconds

    def test_endpoint_specific_thresholds(self):
        """Test endpoint-specific performance thresholds."""
        http_thresholds = self.config.get_performance_thresholds("http_response_time")

        # Should have endpoint-specific overrides
        endpoint_specific = http_thresholds.get("endpoint_specific", {})
        self.assertIsInstance(endpoint_specific, dict)

        # Should have some endpoint overrides
        if endpoint_specific:
            for endpoint, thresholds in endpoint_specific.items():
                self.assertTrue(endpoint.startswith("/"))
                self.assertIn("p95_max", thresholds)


if __name__ == "__main__":
    unittest.main()
