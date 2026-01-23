"""
Unit Tests for FastAPI Monitoring Configuration

Tests cover:
- Alert rule configuration loading and validation
- Health check configuration management
- Performance threshold settings
- Circuit breaker configuration
- FastAPI-specific alert rule creation
- Configuration helper functions

Test Count: 8+ individual test methods
Coverage Areas: Configuration management, validation, FastAPI integration
"""

import unittest
from unittest.mock import patch, MagicMock

from monitoring.metrics_config import (
    FastAPIMetricsConfig, FASTAPI_ALERT_RULES,
    get_http_performance_alerts, get_database_alerts,
    get_security_alerts, get_resource_alerts,
    get_api_reliability_alerts, get_scalability_alerts,
    create_fastapi_alert_rule, create_database_health_check,
    create_redis_health_check, create_external_api_health_check
)


class TestFastAPIMetricsConfig(unittest.TestCase):
    """Test FastAPI metrics configuration management."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = FastAPIMetricsConfig()

    def test_config_initialization(self):
        """Test configuration initializes properly."""
        self.assertIsInstance(self.config, FastAPIMetricsConfig)
        self.assertIsNotNone(self.config._config)

    def test_alert_rules_loading(self):
        """Test alert rules are loaded correctly."""
        rules = self.config.get_alert_rules()
        self.assertIsInstance(rules, list)
        self.assertGreater(len(rules), 0)

        # Check each rule has required fields
        for rule in rules:
            self.assertIn("name", rule.__dict__)
            self.assertIn("description", rule.__dict__)
            self.assertIn("severity", rule.__dict__)

    def test_health_check_config(self):
        """Test health check configuration access."""
        db_config = self.config.get_health_check_config("database")
        self.assertIsInstance(db_config, dict)
        self.assertIn("timeout", db_config)
        self.assertIn("weight", db_config)

    def test_performance_thresholds(self):
        """Test performance threshold configuration."""
        http_thresholds = self.config.get_performance_thresholds("http_response_time")
        self.assertIsInstance(http_thresholds, dict)
        self.assertIn("p95_max", http_thresholds)

    def test_circuit_breaker_config(self):
        """Test circuit breaker configuration."""
        db_breaker_config = self.config.get_circuit_breaker_config("database")
        self.assertIsInstance(db_breaker_config, dict)
        self.assertIn("failure_threshold", db_breaker_config)
        self.assertIn("recovery_timeout", db_breaker_config)

    def test_monitoring_settings(self):
        """Test monitoring settings access."""
        settings = self.config.get_monitoring_settings()
        self.assertIsInstance(settings, dict)
        self.assertIn("metrics_history_limit", settings)
        self.assertIn("alert_check_interval", settings)


class TestAlertRuleFiltering(unittest.TestCase):
    """Test alert rule filtering functions."""

    def test_http_performance_alerts(self):
        """Test HTTP performance alert filtering."""
        http_alerts = get_http_performance_alerts()
        self.assertIsInstance(http_alerts, list)

        for alert in http_alerts:
            self.assertIn("http", alert.name)
            self.assertEqual(alert.labels.get("type"), "performance")

    def test_database_alerts(self):
        """Test database alert filtering."""
        db_alerts = get_database_alerts()
        self.assertIsInstance(db_alerts, list)

        for alert in db_alerts:
            self.assertTrue(
                "db" in alert.name or
                alert.labels.get("component") == "database"
            )

    def test_security_alerts(self):
        """Test security alert filtering."""
        security_alerts = get_security_alerts()
        self.assertIsInstance(security_alerts, list)

        for alert in security_alerts:
            self.assertTrue(
                alert.labels.get("type") == "security" or
                "auth" in alert.name
            )

    def test_resource_alerts(self):
        """Test resource alert filtering."""
        resource_alerts = get_resource_alerts()
        self.assertIsInstance(resource_alerts, list)

        for alert in resource_alerts:
            self.assertTrue(
                alert.labels.get("type") == "resources" or
                "system" in alert.labels.get("component", "")
            )

    def test_api_reliability_alerts(self):
        """Test API reliability alert filtering."""
        reliability_alerts = get_api_reliability_alerts()
        self.assertIsInstance(reliability_alerts, list)

        for alert in reliability_alerts:
            self.assertEqual(alert.labels.get("type"), "reliability")

    def test_scalability_alerts(self):
        """Test scalability alert filtering."""
        scalability_alerts = get_scalability_alerts()
        self.assertIsInstance(scalability_alerts, list)

        for alert in scalability_alerts:
            self.assertTrue(
                alert.labels.get("type") == "scalability" or
                "rate_limit" in alert.name
            )


class TestCustomAlertRuleCreation(unittest.TestCase):
    """Test custom alert rule creation."""

    def test_create_fastapi_alert_rule(self):
        """Test creating custom FastAPI alert rules."""
        from monitoring.metrics import AlertSeverity

        rule = create_fastapi_alert_rule(
            name="custom_test_alert",
            description="Custom test alert",
            metric_name="custom_metric",
            condition="value > 100",
            severity=AlertSeverity.WARNING,
            cooldown_seconds=120,
            component="test_component",
            alert_type="performance"
        )

        self.assertEqual(rule.name, "custom_test_alert")
        self.assertEqual(rule.description, "Custom test alert")
        self.assertEqual(rule.metric_name, "custom_metric")
        self.assertEqual(rule.condition, "value > 100")
        self.assertEqual(rule.severity, AlertSeverity.WARNING)
        self.assertEqual(rule.cooldown_seconds, 120)
        self.assertEqual(rule.labels["component"], "test_component")
        self.assertEqual(rule.labels["type"], "performance")

    def test_alert_rule_validation(self):
        """Test alert rule validation."""
        from monitoring.metrics import AlertSeverity

        # Valid rule
        rule = create_fastapi_alert_rule(
            name="valid_rule",
            description="Valid rule",
            metric_name="test_metric",
            condition="value > 50",
            severity=AlertSeverity.INFO
        )

        self.assertIsNotNone(rule)

        # Test condition evaluation
        self.assertTrue(self._evaluate_condition(rule.condition, 60))
        self.assertFalse(self._evaluate_condition(rule.condition, 40))

    def _evaluate_condition(self, condition: str, value: float) -> bool:
        """Helper to evaluate alert conditions."""
        try:
            condition = condition.replace("value", str(value))
            return eval(condition, {"__builtins__": {}}, {})
        except Exception:
            return False


class TestHealthCheckHelpers(unittest.TestCase):
    """Test health check helper functions."""

    @patch('sqlalchemy.orm.Session')
    def test_database_health_check_creation(self, mock_session_class):
        """Test database health check creation."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session

        # Mock successful database operation
        mock_session.execute.return_value = None

        health_check = create_database_health_check(lambda: mock_session)

        result = health_check()

        self.assertEqual(result["component"], "database")
        self.assertEqual(result["status"], "healthy")
        self.assertGreater(result["score"], 0.8)
        self.assertIn("Database connection healthy", result["message"])

    def test_database_health_check_failure(self):
        """Test database health check failure handling."""
        def failing_session_factory():
            raise Exception("Connection failed")

        health_check = create_database_health_check(failing_session_factory)

        result = health_check()

        self.assertEqual(result["component"], "database")
        self.assertEqual(result["status"], "unhealthy")
        self.assertEqual(result["score"], 0.0)
        self.assertIn("Database health check failed", result["message"])

    def test_redis_health_check_creation(self):
        """Test Redis health check creation."""
        try:
            import redis
        except ImportError:
            self.skipTest("Redis not available")

        with patch('redis.Redis') as mock_redis_class:
            mock_redis = MagicMock()
            mock_redis_class.return_value = mock_redis
            mock_redis.ping.return_value = True

            health_check = create_redis_health_check(lambda: mock_redis)

            result = health_check()

            self.assertEqual(result["component"], "redis")
            self.assertEqual(result["status"], "healthy")
            self.assertGreater(result["score"], 0.8)

    @patch('requests.get')
    def test_external_api_health_check_creation(self, mock_get):
        """Test external API health check creation."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        health_check = create_external_api_health_check("https://api.example.com")

        result = health_check()

        self.assertEqual(result["component"], "external_api_https://api.example.com")
        self.assertEqual(result["status"], "healthy")
        self.assertEqual(result["score"], 1.0)

    @patch('requests.get')
    def test_external_api_health_check_degraded(self, mock_get):
        """Test external API health check degraded response."""
        mock_response = MagicMock()
        mock_response.status_code = 503
        mock_get.return_value = mock_response

        health_check = create_external_api_health_check("https://api.example.com")

        result = health_check()

        self.assertEqual(result["status"], "degraded")
        self.assertEqual(result["score"], 0.5)

    @patch('requests.get')
    def test_external_api_health_check_failure(self, mock_get):
        """Test external API health check failure."""
        mock_get.side_effect = Exception("Connection timeout")

        health_check = create_external_api_health_check("https://api.example.com")

        result = health_check()

        self.assertEqual(result["status"], "unhealthy")
        self.assertEqual(result["score"], 0.0)
        self.assertIn("External API", result["message"])


class TestConfigurationIntegration(unittest.TestCase):
    """Test configuration integration scenarios."""

    def test_full_fastapi_config_loading(self):
        """Test loading complete FastAPI configuration."""
        config = FastAPIMetricsConfig()

        # Should have all major sections
        self.assertIn("alert_rules", config._config)
        self.assertIn("health_checks", config._config)
        self.assertIn("performance_thresholds", config._config)
        self.assertIn("circuit_breakers", config._config)
        self.assertIn("monitoring_settings", config._config)

    def test_alert_rules_count(self):
        """Test expected number of alert rules."""
        config = FastAPIMetricsConfig()
        rules = config.get_alert_rules()

        # Should have substantial number of rules for comprehensive monitoring
        self.assertGreater(len(rules), 15)

    def test_health_check_components(self):
        """Test expected health check components."""
        config = FastAPIMetricsConfig()
        health_config = config._config["health_checks"]

        expected_components = [
            "database", "redis", "external_apis",
            "file_system", "background_tasks", "system_resources", "application"
        ]

        for component in expected_components:
            self.assertIn(component, health_config)

    def test_circuit_breaker_components(self):
        """Test expected circuit breaker components."""
        config = FastAPIMetricsConfig()
        breaker_config = config._config["circuit_breakers"]

        expected_components = [
            "database", "external_apis", "redis_cache",
            "file_operations", "email_service", "payment_gateway"
        ]

        for component in expected_components:
            self.assertIn(component, breaker_config)

    def test_performance_thresholds_completeness(self):
        """Test performance thresholds cover all expected areas."""
        config = FastAPIMetricsConfig()
        thresholds = config._config["performance_thresholds"]

        expected_areas = [
            "http_response_time", "database_query_time",
            "external_api_call_time", "file_upload_time",
            "background_task_processing", "websocket_message_processing",
            "authentication_time"
        ]

        for area in expected_areas:
            self.assertIn(area, thresholds)
            area_config = thresholds[area]
            self.assertIn("p95_max", area_config)
            self.assertIn("p99_max", area_config)


if __name__ == "__main__":
    unittest.main()