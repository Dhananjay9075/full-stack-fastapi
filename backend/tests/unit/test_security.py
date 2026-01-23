"""
Tests for security utilities and JWT token handling.
"""

import time
from datetime import timedelta

import jwt
import pytest

from app.core.security import create_access_token
from app.core.config import settings


def test_create_access_token_expiration():
    """Test that JWT tokens have proper expiration timestamps."""
    # Create a token that expires in 1 minute
    expires_delta = timedelta(minutes=1)
    subject = "test@example.com"

    token = create_access_token(subject, expires_delta)

    # Decode the token without verification to check the payload
    decoded = jwt.decode(token, options={"verify_signature": False})

    # Check that exp is a number (timestamp), not a datetime object
    assert isinstance(decoded["exp"], (int, float)), "JWT exp claim should be a timestamp"

    # Check that the expiration is in the future
    current_time = time.time()
    assert decoded["exp"] > current_time, "Token should expire in the future"

    # Check that the expiration is approximately 1 minute from now
    expected_exp = current_time + 60  # 1 minute = 60 seconds
    assert abs(decoded["exp"] - expected_exp) < 5, "Token expiration should be approximately 1 minute from now"


def test_create_access_token_subject():
    """Test that JWT tokens contain the correct subject."""
    subject = "user123"
    expires_delta = timedelta(hours=1)

    token = create_access_token(subject, expires_delta)

    # Decode the token
    decoded = jwt.decode(token, options={"verify_signature": False})

    assert decoded["sub"] == subject, "Token should contain the correct subject"


def test_create_access_token_algorithm():
    """Test that JWT tokens use the correct algorithm."""
    subject = "test@example.com"
    expires_delta = timedelta(hours=1)

    token = create_access_token(subject, expires_delta)

    # Decode and verify the token with the correct algorithm
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])

    assert decoded["sub"] == subject, "Token should be verifiable with HS256 algorithm"