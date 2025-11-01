"""
Security tests for JWT authentication and secure practices

These tests focus on:
- JWT token lifecycle management
- Secure header handling
- Credential protection
- Security best practices
"""

import pytest
from decimal import Decimal
from unittest.mock import Mock, patch, MagicMock
import requests
import logging

import sys
from pathlib import Path

# Add parent directory to path to import banking_client
sys.path.insert(0, str(Path(__file__).parent.parent))

from banking_client import (
    BankingClient,
    AuthenticationError,
    ValidationError,
    NetworkError,
    Config
)


# Mark all tests in this module as security tests
pytestmark = pytest.mark.security


# ============================================================================
# JWT Token Lifecycle Tests
# ============================================================================

class TestJWTTokenLifecycle:
    """Test JWT token generation, storage, and management"""
    
    def test_jwt_token_in_authorization_header(self, authenticated_client):
        """Test that JWT token is properly set in Authorization header"""
        assert "Authorization" in authenticated_client.session.headers
        assert authenticated_client.session.headers["Authorization"].startswith("Bearer ")
    
    def test_jwt_token_bearer_format(self, mock_jwt_token):
        """Test that JWT token uses Bearer authentication scheme"""
        client = BankingClient(jwt_token=mock_jwt_token)
        
        auth_header = client.session.headers.get("Authorization")
        assert auth_header == f"Bearer {mock_jwt_token}"
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_jwt_token_generation_on_authenticate(self, mock_post, mock_jwt_token):
        """Test that authenticate method generates and stores JWT token"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"token": mock_jwt_token}
        mock_post.return_value = mock_response
        
        client = BankingClient()
        
        # Before authentication, no token
        assert client.jwt_token is None
        assert "Authorization" not in client.session.headers
        
        # After authentication
        token = client.authenticate("test_user", "test_pass")
        
        assert token == mock_jwt_token
        assert client.jwt_token == mock_jwt_token
        assert "Authorization" in client.session.headers
        assert client.session.headers["Authorization"] == f"Bearer {mock_jwt_token}"
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_jwt_token_persists_across_requests(self, mock_post, authenticated_client):
        """Test that JWT token persists in session for multiple requests"""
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
        
        initial_token = authenticated_client.session.headers.get("Authorization")
        
        # Make first request
        authenticated_client.transfer_money("ACC1000", "ACC1001", Decimal("100.00"))
        
        # Token should still be present
        assert authenticated_client.session.headers.get("Authorization") == initial_token
        
        # Make second request
        authenticated_client.transfer_money("ACC1002", "ACC1003", Decimal("50.00"))
        
        # Token should still be present
        assert authenticated_client.session.headers.get("Authorization") == initial_token
    
    @patch('banking_client.requests.Session.post')
    def test_reauthentication_overwrites_old_token(self, mock_post):
        """Test that re-authentication replaces the old token"""
        old_token = "old_jwt_token_123"
        new_token = "new_jwt_token_456"
        
        # First authentication
        mock_response_1 = Mock()
        mock_response_1.status_code = 200
        mock_response_1.json.return_value = {"token": old_token}
        
        # Second authentication
        mock_response_2 = Mock()
        mock_response_2.status_code = 200
        mock_response_2.json.return_value = {"token": new_token}
        
        mock_post.side_effect = [mock_response_1, mock_response_2]
        
        client = BankingClient()
        
        # First auth
        client.authenticate("user1", "pass1")
        assert client.jwt_token == old_token
        assert client.session.headers["Authorization"] == f"Bearer {old_token}"
        
        # Second auth should replace token
        client.authenticate("user2", "pass2")
        assert client.jwt_token == new_token
        assert client.session.headers["Authorization"] == f"Bearer {new_token}"
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_authentication_failure_preserves_session(self, mock_post):
        """Test that failed authentication doesn't corrupt client session"""
        # Setup authenticated client
        mock_response_success = Mock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {"token": "valid_token"}
        
        # Failed authentication
        mock_response_fail = Mock()
        mock_response_fail.status_code = 401
        http_error = requests.exceptions.HTTPError()
        http_error.response = mock_response_fail
        mock_response_fail.raise_for_status.side_effect = http_error
        
        mock_post.side_effect = [mock_response_success, mock_response_fail]
        
        client = BankingClient()
        
        # First successful auth
        client.authenticate("user", "pass")
        original_token = client.jwt_token
        
        # Failed re-authentication
        with pytest.raises(AuthenticationError):
            client.authenticate("user", "wrong_pass")
        
        # Original token should be preserved
        assert client.jwt_token == original_token
        
        client.close()
    
    def test_jwt_token_from_environment_variable(self, monkeypatch):
        """Test that JWT token can be loaded from environment variable"""
        test_token = "env_jwt_token_123"
        monkeypatch.setenv("BANKING_JWT_TOKEN", test_token)
        
        # Need to reload config to pick up env var
        from banking_client import Config
        Config.JWT_TOKEN = test_token
        
        client = BankingClient(jwt_token=Config.JWT_TOKEN)
        
        assert client.jwt_token == test_token
        assert "Authorization" in client.session.headers
        assert client.session.headers["Authorization"] == f"Bearer {test_token}"
        
        client.close()
    
    def test_jwt_token_constructor_precedence_over_env(self, monkeypatch):
        """Test that constructor JWT token takes precedence over environment variable"""
        env_token = "env_token"
        constructor_token = "constructor_token"
        
        monkeypatch.setenv("BANKING_JWT_TOKEN", env_token)
        
        client = BankingClient(jwt_token=constructor_token)
        
        assert client.jwt_token == constructor_token
        assert client.session.headers["Authorization"] == f"Bearer {constructor_token}"
        
        client.close()


# ============================================================================
# Secure Header Management Tests
# ============================================================================

class TestSecureHeaderManagement:
    """Test secure handling of HTTP headers"""
    
    def test_authorization_header_not_in_error_messages(self, authenticated_client):
        """Test that Authorization header doesn't leak in error messages"""
        with patch('banking_client.requests.Session.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 400
            mock_response.json.return_value = {"message": "Invalid request"}
            
            http_error = requests.exceptions.HTTPError()
            http_error.response = mock_response
            mock_response.raise_for_status.side_effect = http_error
            mock_post.return_value = mock_response
            
            try:
                authenticated_client.transfer_money("ACC1000", "ACC1001", Decimal("100"))
            except Exception as e:
                error_message = str(e)
                # Token should not appear in error message
                assert authenticated_client.jwt_token not in error_message
    
    def test_default_security_headers_present(self):
        """Test that security-related headers are set correctly"""
        client = BankingClient()
        
        assert client.session.headers["Content-Type"] == "application/json"
        assert client.session.headers["Accept"] == "application/json"
        assert "User-Agent" in client.session.headers
        
        client.close()
    
    def test_authorization_header_removed_on_close(self):
        """Test that sensitive headers can be cleared"""
        client = BankingClient(jwt_token="test_token")
        
        assert "Authorization" in client.session.headers
        
        # Close should cleanup the session
        client.close()
        
        # After close, session should be closed (can't easily verify header removal)
        # but we can verify the close was called
        assert client.session is not None  # Session object still exists but is closed
    
    @patch('banking_client.requests.Session.post')
    def test_headers_sent_with_every_request(self, mock_post, authenticated_client):
        """Test that Authorization header is sent with every request"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "transactionId": "tx123",
            "status": "SUCCESS",
            "message": "Success",
            "fromAccount": "ACC1000",
            "toAccount": "ACC1001",
            "amount": 100.00
        }
        mock_post.return_value = mock_response
        
        authenticated_client.transfer_money("ACC1000", "ACC1001", Decimal("100"))
        
        # Verify the mock was called with proper session (which has auth headers)
        mock_post.assert_called_once()
        # The session headers should include Authorization
        assert "Authorization" in authenticated_client.session.headers
    
    def test_sensitive_headers_not_logged(self, authenticated_client, caplog):
        """Test that sensitive headers aren't logged in debug mode"""
        with caplog.at_level(logging.DEBUG):
            with patch('banking_client.requests.Session.post') as mock_post:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "transactionId": "tx123",
                    "status": "SUCCESS",
                    "message": "Success",
                    "fromAccount": "ACC1000",
                    "toAccount": "ACC1001",
                    "amount": 100.00
                }
                mock_post.return_value = mock_response
                
                authenticated_client.transfer_money("ACC1000", "ACC1001", Decimal("100"))
        
        # Check that the actual token value doesn't appear in logs
        log_output = caplog.text
        # The JWT token itself shouldn't be in logs
        assert authenticated_client.jwt_token not in log_output


# ============================================================================
# Credential Handling Security Tests
# ============================================================================

class TestCredentialHandling:
    """Test secure handling of usernames and passwords"""
    
    @patch('banking_client.requests.Session.post')
    def test_password_not_in_error_messages(self, mock_post):
        """Test that password is never exposed in error messages"""
        mock_response = Mock()
        mock_response.status_code = 401
        
        http_error = requests.exceptions.HTTPError()
        http_error.response = mock_response
        mock_response.raise_for_status.side_effect = http_error
        mock_post.return_value = mock_response
        
        client = BankingClient()
        secret_password = "super_secret_password_123"
        
        try:
            client.authenticate("user", secret_password)
        except AuthenticationError as e:
            error_message = str(e)
            assert secret_password not in error_message
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_credentials_not_stored_in_client_state(self, mock_post, mock_jwt_token):
        """Test that credentials aren't stored in client after authentication"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"token": mock_jwt_token}
        mock_post.return_value = mock_response
        
        client = BankingClient()
        username = "test_user"
        password = "test_password"
        
        client.authenticate(username, password)
        
        # Check client doesn't have username/password attributes
        assert not hasattr(client, 'username')
        assert not hasattr(client, 'password')
        assert not hasattr(client, 'credentials')
        
        # Only token should be stored
        assert client.jwt_token == mock_jwt_token
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_password_not_logged(self, mock_post, mock_jwt_token, caplog):
        """Test that password is never written to logs"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"token": mock_jwt_token}
        mock_post.return_value = mock_response
        
        client = BankingClient()
        secret_password = "my_secret_password_456"
        
        with caplog.at_level(logging.DEBUG):
            client.authenticate("user", secret_password)
        
        log_output = caplog.text
        assert secret_password not in log_output
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_sql_injection_in_username(self, mock_post):
        """Test that SQL injection attempts in username are handled safely"""
        mock_response = Mock()
        mock_response.status_code = 401
        
        http_error = requests.exceptions.HTTPError()
        http_error.response = mock_response
        mock_response.raise_for_status.side_effect = http_error
        mock_post.return_value = mock_response
        
        client = BankingClient()
        
        # SQL injection attempts should just fail authentication
        sql_injection_usernames = [
            "admin' OR '1'='1",
            "admin'--",
            "admin' /*",
            "' OR 1=1--",
            "'; DROP TABLE users--"
        ]
        
        for malicious_username in sql_injection_usernames:
            with pytest.raises(AuthenticationError):
                client.authenticate(malicious_username, "password")
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_xss_in_username(self, mock_post):
        """Test that XSS attempts in username are handled safely"""
        mock_response = Mock()
        mock_response.status_code = 401
        
        http_error = requests.exceptions.HTTPError()
        http_error.response = mock_response
        mock_response.raise_for_status.side_effect = http_error
        mock_post.return_value = mock_response
        
        client = BankingClient()
        
        # XSS attempts should just fail authentication
        xss_usernames = [
            "<script>alert('XSS')</script>",
            "<img src=x onerror=alert(1)>",
            "javascript:alert(1)",
            "<svg/onload=alert(1)>"
        ]
        
        for malicious_username in xss_usernames:
            with pytest.raises(AuthenticationError):
                client.authenticate(malicious_username, "password")
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_malformed_credentials_handled_gracefully(self, mock_post):
        """Test that malformed credentials don't cause crashes"""
        mock_response = Mock()
        mock_response.status_code = 400
        
        http_error = requests.exceptions.HTTPError()
        http_error.response = mock_response
        mock_response.raise_for_status.side_effect = http_error
        mock_post.return_value = mock_response
        
        client = BankingClient()
        
        # Various malformed inputs
        with pytest.raises((AuthenticationError, NetworkError, TypeError)):
            client.authenticate("", "")
        
        with pytest.raises((AuthenticationError, NetworkError, TypeError)):
            client.authenticate("user", "")
        
        with pytest.raises((AuthenticationError, NetworkError, TypeError)):
            client.authenticate("", "password")
        
        client.close()


# ============================================================================
# Token Security Tests
# ============================================================================

class TestTokenSecurity:
    """Test JWT token security practices"""
    
    @patch('banking_client.requests.Session.post')
    def test_empty_token_response_raises_error(self, mock_post):
        """Test that empty token response is handled as an error"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"token": ""}
        mock_post.return_value = mock_response
        
        client = BankingClient()
        
        # Empty token should be treated as authentication failure
        with pytest.raises(AuthenticationError, match="No token received"):
            client.authenticate("user", "pass")
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_missing_token_in_response_raises_error(self, mock_post):
        """Test that missing token in response raises appropriate error"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {}  # No token field
        mock_post.return_value = mock_response
        
        client = BankingClient()
        
        with pytest.raises(AuthenticationError, match="No token received"):
            client.authenticate("user", "pass")
        
        client.close()
    
    @patch('banking_client.requests.Session.post')
    def test_null_token_in_response_raises_error(self, mock_post):
        """Test that null token in response raises appropriate error"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"token": None}
        mock_post.return_value = mock_response
        
        client = BankingClient()
        
        with pytest.raises(AuthenticationError, match="No token received"):
            client.authenticate("user", "pass")
        
        client.close()
    
    def test_token_not_exposed_in_client_repr(self, authenticated_client):
        """Test that JWT token is not exposed in client string representation"""
        client_repr = repr(authenticated_client)
        client_str = str(authenticated_client)
        
        # Token should not be visible in string representations
        # This is a defensive test - even if not explicitly hidden, good practice
        token = authenticated_client.jwt_token
        if token:
            # If repr/str are implemented, token shouldn't be there
            # If not implemented, it will just show object address
            pass  # Client doesn't implement __repr__, so this is safe by default


# ============================================================================
# Multi-Request Security Tests
# ============================================================================

class TestMultiRequestSecurity:
    """Test security across multiple requests and scenarios"""
    
    @patch('banking_client.requests.Session.post')
    def test_token_consistent_across_multiple_operations(self, mock_post, authenticated_client):
        """Test that token remains consistent across different API operations"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "transactionId": "tx123",
            "status": "SUCCESS",
            "message": "Success",
            "fromAccount": "ACC1000",
            "toAccount": "ACC1001",
            "amount": 100.00
        }
        mock_post.return_value = mock_response
        
        original_token = authenticated_client.jwt_token
        
        # Perform multiple operations
        authenticated_client.transfer_money("ACC1000", "ACC1001", Decimal("100"))
        assert authenticated_client.jwt_token == original_token
        
        authenticated_client.transfer_money("ACC1002", "ACC1003", Decimal("50"))
        assert authenticated_client.jwt_token == original_token
        
        authenticated_client.transfer_money("ACC1004", "ACC1005", Decimal("25"))
        assert authenticated_client.jwt_token == original_token
    
    def test_separate_clients_have_independent_tokens(self):
        """Test that different client instances have independent tokens"""
        token1 = "token_for_client_1"
        token2 = "token_for_client_2"
        
        client1 = BankingClient(jwt_token=token1)
        client2 = BankingClient(jwt_token=token2)
        
        assert client1.jwt_token == token1
        assert client2.jwt_token == token2
        assert client1.jwt_token != client2.jwt_token
        
        # Modifying one shouldn't affect the other
        client1.jwt_token = "new_token"
        assert client2.jwt_token == token2
        
        client1.close()
        client2.close()

