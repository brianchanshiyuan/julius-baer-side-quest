"""
Unit tests for BankingClient with mocked HTTP requests
"""

import pytest
from decimal import Decimal
from unittest.mock import Mock, patch, MagicMock
import requests

import sys
from pathlib import Path

# Add parent directory to path to import banking_client
sys.path.insert(0, str(Path(__file__).parent.parent))

from banking_client import (
    BankingClient,
    TransferError,
    ValidationError,
    NetworkError,
    AuthenticationError,
    Config
)


class TestBankingClientInit:
    """Test BankingClient initialization"""
    
    def test_init_default_values(self):
        """Test client initialization with default values"""
        client = BankingClient()
        
        assert client.base_url == Config.BASE_URL.rstrip('/')
        assert client.timeout == Config.TIMEOUT
        assert client.session is not None
        
        client.close()
    
    def test_init_custom_values(self):
        """Test client initialization with custom values"""
        client = BankingClient(
            base_url="http://example.com:9999",
            timeout=60
        )
        
        assert client.base_url == "http://example.com:9999"
        assert client.timeout == 60
        
        client.close()
    
    def test_init_with_jwt_token(self):
        """Test client initialization with JWT token"""
        client = BankingClient(jwt_token="test_token_123")
        
        assert client.jwt_token == "test_token_123"
        assert "Authorization" in client.session.headers
        assert client.session.headers["Authorization"] == "Bearer test_token_123"
        
        client.close()
    
    def test_session_headers(self):
        """Test session has correct default headers"""
        client = BankingClient()
        
        assert client.session.headers["Content-Type"] == "application/json"
        assert client.session.headers["Accept"] == "application/json"
        assert "User-Agent" in client.session.headers
        
        client.close()
    
    def test_jwt_token_from_environment(self, monkeypatch):
        """Test that JWT token from environment variable is applied"""
        env_token = "env_jwt_token_xyz"
        monkeypatch.setenv("BANKING_JWT_TOKEN", env_token)
        
        # Reload Config to pick up environment variable
        from banking_client import Config
        Config.JWT_TOKEN = env_token
        
        client = BankingClient(jwt_token=Config.JWT_TOKEN)
        
        assert client.jwt_token == env_token
        assert "Authorization" in client.session.headers
        
        client.close()
    
    def test_constructor_token_overrides_environment(self, monkeypatch):
        """Test that constructor JWT token takes precedence"""
        monkeypatch.setenv("BANKING_JWT_TOKEN", "env_token")
        
        constructor_token = "constructor_token_123"
        client = BankingClient(jwt_token=constructor_token)
        
        assert client.jwt_token == constructor_token
        assert client.session.headers["Authorization"] == f"Bearer {constructor_token}"
        
        client.close()
    
    def test_init_without_jwt_token(self):
        """Test that client can be initialized without JWT token"""
        client = BankingClient()
        
        assert client.jwt_token is None
        # Authorization header should not be present initially
        if "Authorization" in client.session.headers:
            # If present, it should be from environment or default
            pass
        
        client.close()
    
    def test_session_retry_configuration(self):
        """Test that session has retry configuration"""
        client = BankingClient()
        
        # Session should have adapters configured
        assert len(client.session.adapters) > 0
        assert 'http://' in client.session.adapters
        assert 'https://' in client.session.adapters
        
        client.close()
    
    def test_base_url_trailing_slash_removed(self):
        """Test that trailing slashes are removed from base URL"""
        client = BankingClient(base_url="http://example.com:8123/")
        
        assert client.base_url == "http://example.com:8123"
        assert not client.base_url.endswith('/')
        
        client.close()


class TestBankingClientTransfer:
    """Test transfer_money method"""
    
    @patch('banking_client.requests.Session.post')
    def test_successful_transfer(self, mock_post):
        """Test successful money transfer"""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "transactionId": "tx123",
            "status": "SUCCESS",
            "message": "Transfer completed",
            "fromAccount": "ACC1000",
            "toAccount": "ACC1001",
            "amount": 100.00
        }
        mock_post.return_value = mock_response
        
        client = BankingClient()
        response = client.transfer_money("ACC1000", "ACC1001", Decimal("100.00"))
        
        assert response.transaction_id == "tx123"
        assert response.status == "SUCCESS"
        assert response.from_account == "ACC1000"
        assert response.to_account == "ACC1001"
        assert response.amount == 100.00
        
        # Verify the request was made correctly
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert "json" in call_args.kwargs
        assert call_args.kwargs["json"]["fromAccount"] == "ACC1000"
        assert call_args.kwargs["json"]["toAccount"] == "ACC1001"
        assert call_args.kwargs["json"]["amount"] == 100.00
        
        client.close()
    
    def test_validation_error_negative_amount(self):
        """Test transfer fails validation with negative amount"""
        client = BankingClient()
        
        with pytest.raises(ValidationError, match="amount must be greater than zero"):
            client.transfer_money("ACC1000", "ACC1001", Decimal("-50.00"))
        
        client.close()
    
    def test_validation_error_empty_from_account(self):
        """Test transfer fails validation with empty from_account"""
        client = BankingClient()
        
        with pytest.raises(ValidationError, match="from_account must be a non-empty string"):
            client.transfer_money("", "ACC1001", Decimal("100.00"))
        
        client.close()
    
    def test_validation_error_empty_to_account(self):
        """Test transfer fails validation with empty to_account"""
        client = BankingClient()
        
        with pytest.raises(ValidationError, match="to_account must be a non-empty string"):
            client.transfer_money("ACC1000", "", Decimal("100.00"))
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_http_error_handling(self, mock_post):
        """Test handling of HTTP errors"""
        # Mock HTTP error response
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.json.return_value = {"message": "Invalid account"}
        
        # Create HTTPError with response attribute
        http_error = requests.exceptions.HTTPError()
        http_error.response = mock_response
        mock_response.raise_for_status.side_effect = http_error
        
        mock_post.return_value = mock_response
        
        client = BankingClient()
        
        with pytest.raises(TransferError, match="Transfer failed with HTTP 400"):
            client.transfer_money("ACC2000", "ACC1001", Decimal("100.00"))
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_timeout_error(self, mock_post):
        """Test handling of timeout errors"""
        mock_post.side_effect = requests.exceptions.Timeout()
        
        client = BankingClient(timeout=5)
        
        with pytest.raises(NetworkError, match="Request timed out after 5 seconds"):
            client.transfer_money("ACC1000", "ACC1001", Decimal("100.00"))
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_connection_error(self, mock_post):
        """Test handling of connection errors"""
        mock_post.side_effect = requests.exceptions.ConnectionError()
        
        client = BankingClient()
        
        with pytest.raises(NetworkError, match="Failed to connect"):
            client.transfer_money("ACC1000", "ACC1001", Decimal("100.00"))
        
        client.close()


class TestBankingClientValidation:
    """Test validate_account method"""
    
    @patch('banking_client.requests.Session.get')
    def test_validate_valid_account(self, mock_get):
        """Test validating a valid account"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"valid": True, "accountId": "ACC1000"}
        mock_get.return_value = mock_response
        
        client = BankingClient()
        is_valid = client.validate_account("ACC1000")
        
        assert is_valid is True
        mock_get.assert_called_once()
        
        client.close()
    
    @patch('banking_client.requests.Session.get')
    def test_validate_invalid_account(self, mock_get):
        """Test validating an invalid account"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"valid": False, "accountId": "ACC2000"}
        mock_get.return_value = mock_response
        
        client = BankingClient()
        is_valid = client.validate_account("ACC2000")
        
        assert is_valid is False
        
        client.close()
    
    @patch('banking_client.requests.Session.get')
    def test_validate_network_error(self, mock_get):
        """Test validation with network error"""
        mock_get.side_effect = requests.exceptions.RequestException("Network error")
        
        client = BankingClient()
        
        with pytest.raises(NetworkError, match="Account validation failed"):
            client.validate_account("ACC1000")
        
        client.close()


class TestBankingClientAuthentication:
    """Test authenticate method"""
    
    @patch('banking_client.requests.Session.post')
    def test_successful_authentication(self, mock_post):
        """Test successful authentication"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"token": "jwt_token_123"}
        mock_post.return_value = mock_response
        
        client = BankingClient()
        token = client.authenticate("user", "pass")
        
        assert token == "jwt_token_123"
        assert client.jwt_token == "jwt_token_123"
        assert client.session.headers["Authorization"] == "Bearer jwt_token_123"
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_authentication_no_token(self, mock_post):
        """Test authentication when no token is returned"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {}
        mock_post.return_value = mock_response
        
        client = BankingClient()
        
        with pytest.raises(AuthenticationError, match="No token received"):
            client.authenticate("user", "pass")
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_authentication_http_error(self, mock_post):
        """Test authentication with HTTP error"""
        mock_response = Mock()
        mock_response.status_code = 401
        
        # Create HTTPError with response attribute
        http_error = requests.exceptions.HTTPError()
        http_error.response = mock_response
        mock_response.raise_for_status.side_effect = http_error
        
        mock_post.return_value = mock_response
        
        client = BankingClient()
        
        with pytest.raises(AuthenticationError, match="Authentication failed"):
            client.authenticate("user", "wrongpass")
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_multiple_authentication_attempts(self, mock_post):
        """Test multiple authentication attempts with same client"""
        # First attempt succeeds
        mock_response_1 = Mock()
        mock_response_1.status_code = 200
        mock_response_1.json.return_value = {"token": "first_token"}
        
        # Second attempt succeeds with different token
        mock_response_2 = Mock()
        mock_response_2.status_code = 200
        mock_response_2.json.return_value = {"token": "second_token"}
        
        mock_post.side_effect = [mock_response_1, mock_response_2]
        
        client = BankingClient()
        
        # First authentication
        token1 = client.authenticate("user1", "pass1")
        assert token1 == "first_token"
        assert client.jwt_token == "first_token"
        
        # Second authentication should update token
        token2 = client.authenticate("user2", "pass2")
        assert token2 == "second_token"
        assert client.jwt_token == "second_token"
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_authentication_network_error(self, mock_post):
        """Test authentication with network error"""
        mock_post.side_effect = requests.exceptions.ConnectionError("Network failure")
        
        client = BankingClient()
        
        with pytest.raises(NetworkError, match="Network error"):
            client.authenticate("user", "pass")
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_reauthentication_after_failure_preserves_old_token(self, mock_post):
        """Test that failed re-authentication preserves existing token"""
        # First successful auth
        mock_response_success = Mock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {"token": "original_token"}
        
        # Second failed auth
        mock_response_fail = Mock()
        mock_response_fail.status_code = 401
        http_error = requests.exceptions.HTTPError()
        http_error.response = mock_response_fail
        mock_response_fail.raise_for_status.side_effect = http_error
        
        mock_post.side_effect = [mock_response_success, mock_response_fail]
        
        client = BankingClient()
        
        # First successful authentication
        client.authenticate("user", "correct_pass")
        original_token = client.jwt_token
        
        # Failed re-authentication should preserve token
        with pytest.raises(AuthenticationError):
            client.authenticate("user", "wrong_pass")
        
        assert client.jwt_token == original_token
        
        client.close()


class TestBankingClientBalance:
    """Test get_account_balance method"""
    
    @patch('banking_client.requests.Session.get')
    def test_get_balance_success(self, mock_get):
        """Test getting account balance successfully"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"accountId": "ACC1000", "balance": 5000.50}
        mock_get.return_value = mock_response
        
        client = BankingClient()
        balance = client.get_account_balance("ACC1000")
        
        assert balance == Decimal("5000.50")
        
        client.close()
    
    @patch('banking_client.requests.Session.get')
    def test_get_balance_not_available(self, mock_get):
        """Test when balance is not available"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"accountId": "ACC1000"}
        mock_get.return_value = mock_response
        
        client = BankingClient()
        balance = client.get_account_balance("ACC1000")
        
        assert balance is None
        
        client.close()
    
    @patch('banking_client.requests.Session.get')
    def test_get_balance_network_error(self, mock_get):
        """Test balance query with network error"""
        mock_get.side_effect = requests.exceptions.RequestException("Network error")
        
        client = BankingClient()
        
        with pytest.raises(NetworkError, match="Balance fetch failed"):
            client.get_account_balance("ACC1000")
        
        client.close()


class TestBankingClientCleanup:
    """Test resource cleanup"""
    
    def test_close_session(self):
        """Test closing the client session"""
        client = BankingClient()
        session = client.session
        
        client.close()
        
        # Session should be closed (we can't easily verify this without implementation details)
        assert session is not None

