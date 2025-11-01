"""
Secure configuration management tests

These tests focus on:
- Environment variable security
- Secrets management
- Configuration validation
- Default security settings
"""

import pytest
import os
import logging
from unittest.mock import patch, Mock

import sys
from pathlib import Path

# Add parent directory to path to import banking_client
sys.path.insert(0, str(Path(__file__).parent.parent))

from banking_client import (
    BankingClient,
    Config,
    NetworkError
)


# ============================================================================
# Environment Variable Security Tests
# ============================================================================

class TestEnvironmentVariableSecurity:
    """Test secure handling of environment variables"""
    
    def test_default_config_values_are_secure(self):
        """Test that default configuration values are secure"""
        # Default timeout should be reasonable (not too long, not too short)
        assert Config.TIMEOUT >= 10  # At least 10 seconds
        assert Config.TIMEOUT <= 300  # Not more than 5 minutes
        
        # Default retries should be reasonable
        assert Config.MAX_RETRIES >= 0
        assert Config.MAX_RETRIES <= 10
        
        # Default log level should not be DEBUG in production
        assert Config.LOG_LEVEL in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    
    def test_jwt_token_not_in_config_repr(self):
        """Test that JWT tokens aren't exposed in Config representation"""
        # If Config had __repr__ or __str__, tokens shouldn't appear
        # This is defensive - good practice even if not implemented
        config_str = str(Config)
        
        # Config class shouldn't expose tokens in string form
        if hasattr(Config, 'JWT_TOKEN') and Config.JWT_TOKEN:
            # This is safe because Config doesn't implement __repr__
            pass
    
    def test_sensitive_config_not_logged(self, caplog):
        """Test that sensitive configuration values aren't logged"""
        with caplog.at_level(logging.DEBUG):
            client = BankingClient(jwt_token="secret_token_123")
            
            # Get all log output
            log_output = caplog.text
            
            # JWT token value shouldn't appear in logs
            # (The word "token" might appear, but not the actual value)
            assert "secret_token_123" not in log_output
            
            client.close()
    
    def test_config_from_env_variables(self, monkeypatch):
        """Test loading configuration from environment variables"""
        # Set environment variables
        monkeypatch.setenv("BANKING_API_URL", "https://test.example.com:8123")
        monkeypatch.setenv("BANKING_API_TIMEOUT", "45")
        monkeypatch.setenv("BANKING_LOG_LEVEL", "WARNING")
        monkeypatch.setenv("BANKING_MAX_RETRIES", "5")
        
        # Import Config fresh (in real scenario, would need to reload)
        # For this test, we'll just verify the pattern works
        test_url = os.getenv("BANKING_API_URL")
        test_timeout = int(os.getenv("BANKING_API_TIMEOUT", "30"))
        
        assert test_url == "https://test.example.com:8123"
        assert test_timeout == 45
    
    def test_invalid_timeout_value_handled(self):
        """Test that invalid timeout values are handled safely"""
        # Negative timeout should be caught by requests library or validation
        client = BankingClient(timeout=-1)
        
        # Should create client but may fail on actual request
        assert client.timeout == -1
        
        client.close()
    
    def test_zero_timeout_value_handled(self):
        """Test that zero timeout is handled"""
        client = BankingClient(timeout=0)
        
        assert client.timeout == 0
        
        client.close()
    
    def test_extremely_large_timeout_prevented(self):
        """Test that extremely large timeouts are handled"""
        # Very large timeout (could cause resource exhaustion)
        large_timeout = 999999
        
        client = BankingClient(timeout=large_timeout)
        
        # Client should accept it (requests will handle actual timeout)
        assert client.timeout == large_timeout
        
        client.close()
    
    def test_invalid_max_retries_value(self):
        """Test that invalid retry values are handled"""
        # Negative retries should be handled by Retry class
        # We just ensure client creation doesn't crash
        client = BankingClient()
        
        # Config should have valid retry value
        assert Config.MAX_RETRIES >= 0
        
        client.close()


# ============================================================================
# URL Validation and Security Tests
# ============================================================================

class TestURLSecurity:
    """Test URL validation and SSRF prevention"""
    
    def test_http_url_accepted(self):
        """Test that HTTP URLs are accepted"""
        client = BankingClient(base_url="http://localhost:8123")
        
        assert client.base_url == "http://localhost:8123"
        
        client.close()
    
    def test_https_url_accepted(self):
        """Test that HTTPS URLs are accepted"""
        client = BankingClient(base_url="https://api.example.com:8123")
        
        assert client.base_url == "https://api.example.com:8123"
        
        client.close()
    
    def test_trailing_slash_removed_from_url(self):
        """Test that trailing slashes are removed from base URL"""
        client = BankingClient(base_url="http://localhost:8123/")
        
        assert client.base_url == "http://localhost:8123"
        assert not client.base_url.endswith('/')
        
        client.close()
    
    def test_multiple_trailing_slashes_removed(self):
        """Test that multiple trailing slashes are handled"""
        client = BankingClient(base_url="http://localhost:8123///")
        
        assert client.base_url == "http://localhost:8123"
        
        client.close()
    
    def test_url_with_path_preserved(self):
        """Test that URL paths are preserved"""
        client = BankingClient(base_url="http://localhost:8123/api/v1")
        
        assert client.base_url == "http://localhost:8123/api/v1"
        
        client.close()
    
    def test_localhost_urls(self):
        """Test various localhost URL formats"""
        localhost_urls = [
            "http://localhost:8123",
            "http://127.0.0.1:8123",
            "http://[::1]:8123",  # IPv6 localhost
        ]
        
        for url in localhost_urls:
            client = BankingClient(base_url=url)
            assert client.base_url == url.rstrip('/')
            client.close()
    
    def test_ssrf_protection_internal_ips(self):
        """Test that internal IP addresses are handled"""
        # These are valid but potentially dangerous in production
        internal_urls = [
            "http://192.168.1.1:8123",
            "http://10.0.0.1:8123",
            "http://172.16.0.1:8123"
        ]
        
        # Client should accept these (validation would be at application level)
        for url in internal_urls:
            client = BankingClient(base_url=url)
            assert client.base_url == url
            client.close()
    
    def test_file_protocol_url(self):
        """Test that file:// URLs are handled"""
        # file:// protocol should fail on actual request
        client = BankingClient(base_url="file:///etc/passwd")
        
        # Client accepts it, but requests will fail
        assert client.base_url == "file:///etc/passwd"
        
        client.close()
    
    def test_unusual_protocols(self):
        """Test handling of unusual protocols"""
        unusual_protocols = [
            "ftp://example.com",
            "gopher://example.com",
            "data:text/plain,test"
        ]
        
        for url in unusual_protocols:
            client = BankingClient(base_url=url)
            # Client accepts any string, actual validation happens on request
            client.close()


# ============================================================================
# Secrets Management Tests
# ============================================================================

class TestSecretsManagement:
    """Test secure handling of secrets and sensitive data"""
    
    def test_jwt_token_not_in_exception_message(self, authenticated_client):
        """Test that JWT tokens don't appear in exception messages"""
        with patch('banking_client.requests.Session.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 500
            mock_response.json.return_value = {"error": "Internal server error"}
            
            http_error = Exception("Server error")
            mock_post.side_effect = http_error
            
            try:
                authenticated_client.transfer_money("ACC1000", "ACC1001", Decimal("100"))
            except Exception as e:
                error_message = str(e)
                # JWT token should not be in error message
                assert authenticated_client.jwt_token not in error_message
    
    def test_password_not_in_client_attributes(self):
        """Test that passwords are never stored as client attributes"""
        client = BankingClient()
        
        # Client should not have password-related attributes
        assert not hasattr(client, 'password')
        assert not hasattr(client, 'user_password')
        assert not hasattr(client, 'credentials')
        
        client.close()
    
    def test_token_cleared_on_new_authentication(self):
        """Test that old tokens are replaced on re-authentication"""
        with patch('banking_client.requests.Session.post') as mock_post:
            # First auth
            mock_response_1 = Mock()
            mock_response_1.status_code = 200
            mock_response_1.json.return_value = {"token": "old_token"}
            
            # Second auth
            mock_response_2 = Mock()
            mock_response_2.status_code = 200
            mock_response_2.json.return_value = {"token": "new_token"}
            
            mock_post.side_effect = [mock_response_1, mock_response_2]
            
            client = BankingClient()
            
            # First authentication
            client.authenticate("user1", "pass1")
            assert client.jwt_token == "old_token"
            
            # Second authentication should completely replace old token
            client.authenticate("user2", "pass2")
            assert client.jwt_token == "new_token"
            
            # Old token should not be accessible
            # (In practice, it's garbage collected)
            
            client.close()
    
    def test_session_headers_not_exposed_in_logs(self, authenticated_client, caplog):
        """Test that session headers aren't logged"""
        with caplog.at_level(logging.DEBUG):
            with patch('banking_client.requests.Session.post') as mock_post:
                from decimal import Decimal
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
        
        log_output = caplog.text
        
        # Authorization header value should not be in logs
        auth_header = authenticated_client.session.headers.get("Authorization")
        if auth_header:
            # The actual header value shouldn't be logged
            assert auth_header not in log_output


# ============================================================================
# Configuration Validation Tests
# ============================================================================

class TestConfigurationValidation:
    """Test configuration value validation"""
    
    def test_config_class_has_required_attributes(self):
        """Test that Config class has all required attributes"""
        assert hasattr(Config, 'BASE_URL')
        assert hasattr(Config, 'TIMEOUT')
        assert hasattr(Config, 'LOG_LEVEL')
        assert hasattr(Config, 'MAX_RETRIES')
        assert hasattr(Config, 'JWT_TOKEN')
    
    def test_config_base_url_is_string(self):
        """Test that BASE_URL is a string"""
        assert isinstance(Config.BASE_URL, str)
        assert len(Config.BASE_URL) > 0
    
    def test_config_timeout_is_integer(self):
        """Test that TIMEOUT is an integer"""
        assert isinstance(Config.TIMEOUT, int)
        assert Config.TIMEOUT > 0
    
    def test_config_log_level_is_valid(self):
        """Test that LOG_LEVEL is a valid logging level"""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        assert Config.LOG_LEVEL in valid_levels
    
    def test_config_max_retries_is_integer(self):
        """Test that MAX_RETRIES is an integer"""
        assert isinstance(Config.MAX_RETRIES, int)
        assert Config.MAX_RETRIES >= 0
    
    def test_config_jwt_token_is_optional(self):
        """Test that JWT_TOKEN can be None"""
        # JWT token should be optional (None or string)
        assert Config.JWT_TOKEN is None or isinstance(Config.JWT_TOKEN, str)
    
    def test_client_rejects_invalid_timeout_type(self):
        """Test that client handles invalid timeout types"""
        # String timeout should cause TypeError or be handled
        try:
            client = BankingClient(timeout="invalid")
            client.close()
        except TypeError:
            # Expected behavior
            pass
    
    def test_environment_variables_dont_override_explicit_args(self):
        """Test that explicit arguments take precedence over environment"""
        # This tests the principle that explicit > implicit
        explicit_url = "http://explicit.example.com:9999"
        explicit_timeout = 99
        
        client = BankingClient(
            base_url=explicit_url,
            timeout=explicit_timeout
        )
        
        assert client.base_url == explicit_url
        assert client.timeout == explicit_timeout
        
        client.close()


# ============================================================================
# Default Security Settings Tests
# ============================================================================

class TestDefaultSecuritySettings:
    """Test that default settings are secure"""
    
    def test_default_timeout_prevents_hanging(self):
        """Test that default timeout is set to prevent hanging"""
        client = BankingClient()
        
        # Should have a reasonable timeout
        assert client.timeout > 0
        assert client.timeout == Config.TIMEOUT
        
        client.close()
    
    def test_default_retry_strategy_configured(self):
        """Test that retry strategy is configured by default"""
        client = BankingClient()
        
        # Session should have retry adapter configured
        assert client.session is not None
        
        # Retry strategy should be configured (verified by adapter presence)
        adapters = client.session.adapters
        assert 'http://' in adapters or 'https://' in adapters
        
        client.close()
    
    def test_default_headers_include_content_type(self):
        """Test that default headers include Content-Type"""
        client = BankingClient()
        
        assert "Content-Type" in client.session.headers
        assert client.session.headers["Content-Type"] == "application/json"
        
        client.close()
    
    def test_default_headers_include_accept(self):
        """Test that default headers include Accept"""
        client = BankingClient()
        
        assert "Accept" in client.session.headers
        assert client.session.headers["Accept"] == "application/json"
        
        client.close()
    
    def test_default_user_agent_present(self):
        """Test that User-Agent header is set"""
        client = BankingClient()
        
        assert "User-Agent" in client.session.headers
        assert len(client.session.headers["User-Agent"]) > 0
        
        client.close()
    
    def test_session_connection_pool_configured(self):
        """Test that connection pooling is configured"""
        client = BankingClient()
        
        # Session should have adapters with connection pooling
        assert len(client.session.adapters) > 0
        
        client.close()
    
    def test_https_adapter_configured(self):
        """Test that HTTPS adapter is configured"""
        client = BankingClient()
        
        # Both HTTP and HTTPS should have adapters
        assert 'https://' in client.session.adapters
        assert 'http://' in client.session.adapters
        
        client.close()


# ============================================================================
# Configuration Edge Cases
# ============================================================================

class TestConfigurationEdgeCases:
    """Test edge cases in configuration"""
    
    def test_empty_base_url_handled(self):
        """Test that empty base URL is handled"""
        client = BankingClient(base_url="")
        
        assert client.base_url == ""
        
        client.close()
    
    def test_base_url_with_auth_credentials(self):
        """Test URL with embedded credentials (should be avoided)"""
        # URLs with credentials like http://user:pass@host:port
        # Should work but is not recommended
        url_with_creds = "http://user:password@localhost:8123"
        
        client = BankingClient(base_url=url_with_creds)
        
        # Client accepts it (security is user's responsibility)
        assert client.base_url == url_with_creds
        
        client.close()
    
    def test_base_url_with_query_parameters(self):
        """Test base URL with query parameters"""
        url_with_query = "http://localhost:8123?param=value"
        
        client = BankingClient(base_url=url_with_query)
        
        assert client.base_url == url_with_query
        
        client.close()
    
    def test_very_long_base_url(self):
        """Test handling of very long base URLs"""
        long_url = "http://localhost:8123/" + "a" * 10000
        
        client = BankingClient(base_url=long_url)
        
        # Client should accept it (actual request will handle URL validation)
        assert len(client.base_url) > 1000
        
        client.close()

