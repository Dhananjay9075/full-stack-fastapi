"""
Test for utils.py docstring improvements.
"""

from app.utils import generate_test_email


def test_generate_test_email_returns_correct_structure():
    """Test that generate_test_email returns EmailData with proper structure."""
    email_to = "test@example.com"
    result = generate_test_email(email_to)

    # Check that it returns EmailData
    assert hasattr(result, 'html_content')
    assert hasattr(result, 'subject')

    # Check that subject contains expected text
    assert "Test email" in result.subject

    # Check that html_content is not empty
    assert isinstance(result.html_content, str)
    assert len(result.html_content) > 0

    # Check that the email contains the recipient
    assert email_to in result.html_content
