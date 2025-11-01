"""
Pytest configuration and shared fixtures
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from banking_client import BankingClient


def pytest_configure(config):
    """Configure pytest"""
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "security: mark test as a security test"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection"""
    # Add unit marker to all tests that don't have integration marker
    for item in items:
        if "integration" not in item.keywords:
            item.add_marker(pytest.mark.unit)


# ============================================================================
# Security Test Fixtures
# ============================================================================

@pytest.fixture
def mock_jwt_token():
    """Generate a mock JWT token for testing"""
    return "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0dXNlciIsImlhdCI6MTYwOTQ1OTIwMCwiZXhwIjoxNjA5NDYyODAwfQ.test_signature"


@pytest.fixture
def authenticated_client(mock_jwt_token):
    """Provide a BankingClient with JWT token pre-configured"""
    client = BankingClient(jwt_token=mock_jwt_token)
    yield client
    client.close()


@pytest.fixture
def mock_credentials():
    """Provide safe test credentials"""
    return {
        "username": "test_user",
        "password": "test_password_123",
        "invalid_username": "invalid_user",
        "invalid_password": "wrong_password"
    }


@pytest.fixture
def mock_auth_response(mock_jwt_token):
    """Mock successful authentication response"""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"token": mock_jwt_token}
    return mock_response


@pytest.fixture
def secure_client():
    """Provide a BankingClient configured with secure defaults"""
    client = BankingClient(
        base_url="https://localhost:8123",  # HTTPS
        timeout=30
    )
    yield client
    client.close()

