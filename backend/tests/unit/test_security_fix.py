"""
Test for JWT security fix - ensures tokens expire properly.
"""

import time
from datetime import timedelta

import jwt

from app.core.security import create_access_token


def test_jwt_expiration_uses_timestamp():
    """Test that JWT exp claim uses timestamp, not datetime object."""
    token = create_access_token("test@example.com", timedelta(minutes=5))

    # Decode without verification to check payload
    decoded = jwt.decode(token, options={"verify_signature": False})

    # exp should be a numeric timestamp
    assert isinstance(decoded["exp"], (int, float)), "JWT exp should be numeric timestamp"

    # Token should expire in future
    assert decoded["exp"] > time.time(), "Token should expire in future"

    # Should be approximately 5 minutes from now (with small tolerance)
    expected_exp = time.time() + 300  # 5 minutes
    assert abs(decoded["exp"] - expected_exp) < 10, "Token expiration should be ~5 minutes"
