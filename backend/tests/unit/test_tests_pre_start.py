"""
Test for tests_pre_start.py improvements.
"""

from unittest.mock import MagicMock, patch

from app.tests_pre_start import init


def test_init_function_works():
    """Test that the init function works without redundant exception handling."""
    # Mock the database engine and session
    mock_engine = MagicMock()
    mock_session = MagicMock()

    with patch('app.tests_pre_start.Session') as mock_session_class:
        mock_session_class.return_value.__enter__.return_value = mock_session
        mock_session_class.return_value.__exit__.return_value = None

        # This should not raise any exceptions
        init(mock_engine)

        # Verify that a session was created and a query was executed
        mock_session_class.assert_called_once_with(mock_engine)
        mock_session.exec.assert_called_once()
