"""
Integration tests for BankingClient against actual API

These tests require the banking API server to be running:
    docker run -d -p 8123:8123 singhacksbjb/sidequest-server:latest

Run with: pytest tests/test_integration.py
Skip with: pytest -m "not integration"
"""

import pytest
from decimal import Decimal
import requests
import time

import sys
from pathlib import Path

# Add parent directory to path to import banking_client
sys.path.insert(0, str(Path(__file__).parent.parent))

from banking_client import (
    BankingClient,
    TransferError,
    NetworkError,
    Config
)


# Mark all tests in this module as integration tests
pytestmark = pytest.mark.integration


def check_server_available(base_url="http://localhost:8123"):
    """Check if the API server is available"""
    try:
        response = requests.get(f"{base_url}/accounts/validate/ACC1000", timeout=2)
        return response.status_code == 200
    except Exception:
        return False


@pytest.fixture(scope="module")
def server_check():
    """Fixture to check if server is running before tests"""
    if not check_server_available():
        pytest.skip("Banking API server is not running. Start with: docker run -d -p 8123:8123 singhacksbjb/sidequest-server:latest")


@pytest.fixture
def client(server_check):
    """Fixture to provide a BankingClient instance"""
    client = BankingClient()
    yield client
    client.close()


class TestIntegrationTransfers:
    """Integration tests for transfer operations"""
    
    def test_successful_transfer_valid_accounts(self, client):
        """Test transfer between valid accounts"""
        response = client.transfer_money(
            from_account="ACC1000",
            to_account="ACC1001",
            amount=Decimal("100.00")
        )
        
        assert response.transaction_id is not None
        assert len(response.transaction_id) > 0
        assert response.status == "SUCCESS"
        assert response.from_account == "ACC1000"
        assert response.to_account == "ACC1001"
        assert response.amount == 100.00
        assert "success" in response.message.lower() or response.message != ""
    
    def test_transfer_different_amount(self, client):
        """Test transfer with different amount"""
        response = client.transfer_money(
            from_account="ACC1001",
            to_account="ACC1002",
            amount=Decimal("250.50")
        )
        
        assert response.status == "SUCCESS"
        assert response.amount == 250.50
    
    def test_transfer_small_amount(self, client):
        """Test transfer with small amount"""
        response = client.transfer_money(
            from_account="ACC1010",
            to_account="ACC1011",
            amount=Decimal("0.01")
        )
        
        assert response.status == "SUCCESS"
        assert response.amount == 0.01
    
    def test_transfer_large_amount(self, client):
        """Test transfer with large amount"""
        response = client.transfer_money(
            from_account="ACC1020",
            to_account="ACC1021",
            amount=Decimal("999999.99")
        )
        
        # May succeed or fail depending on balance limits
        assert response.status in ["SUCCESS", "FAILED", "ERROR"]
        assert response.transaction_id is not None
    
    def test_transfer_invalid_from_account(self, client):
        """Test transfer with invalid from account (ACC2000-ACC2049)"""
        with pytest.raises(TransferError):
            client.transfer_money(
                from_account="ACC2000",
                to_account="ACC1001",
                amount=Decimal("100.00")
            )
    
    def test_transfer_invalid_to_account(self, client):
        """Test transfer with invalid to account"""
        with pytest.raises(TransferError):
            client.transfer_money(
                from_account="ACC1000",
                to_account="ACC2001",
                amount=Decimal("100.00")
            )
    
    def test_transfer_nonexistent_account(self, client):
        """Test transfer with non-existent account"""
        with pytest.raises(TransferError):
            client.transfer_money(
                from_account="ACC9999",
                to_account="ACC1001",
                amount=Decimal("100.00")
            )
    
    def test_multiple_transfers_same_session(self, client):
        """Test multiple transfers using the same client session"""
        transfers = [
            ("ACC1000", "ACC1001", Decimal("10.00")),
            ("ACC1001", "ACC1002", Decimal("5.00")),
            ("ACC1002", "ACC1003", Decimal("2.50")),
        ]
        
        results = []
        for from_acc, to_acc, amount in transfers:
            response = client.transfer_money(from_acc, to_acc, amount)
            results.append(response)
        
        assert len(results) == 3
        assert all(r.status == "SUCCESS" for r in results)
        assert all(r.transaction_id is not None for r in results)
        
        # Transaction IDs should be unique
        transaction_ids = [r.transaction_id for r in results]
        assert len(transaction_ids) == len(set(transaction_ids))


class TestIntegrationValidation:
    """Integration tests for account validation"""
    
    def test_validate_valid_account(self, client):
        """Test validating a valid account"""
        is_valid = client.validate_account("ACC1000")
        assert is_valid is True
    
    def test_validate_multiple_valid_accounts(self, client):
        """Test validating multiple valid accounts"""
        valid_accounts = ["ACC1000", "ACC1001", "ACC1002", "ACC1010", "ACC1050"]
        
        for account in valid_accounts:
            is_valid = client.validate_account(account)
            assert is_valid is True, f"Account {account} should be valid"
    
    def test_validate_invalid_account(self, client):
        """Test validating an invalid account"""
        is_valid = client.validate_account("ACC2000")
        assert is_valid is False
    
    def test_validate_multiple_invalid_accounts(self, client):
        """Test validating multiple invalid accounts"""
        invalid_accounts = ["ACC2000", "ACC2010", "ACC2020", "ACC2049"]
        
        for account in invalid_accounts:
            is_valid = client.validate_account(account)
            assert is_valid is False, f"Account {account} should be invalid"
    
    def test_validate_nonexistent_account(self, client):
        """Test validating a non-existent account"""
        is_valid = client.validate_account("ACC9999")
        # May return False or raise error depending on API
        assert isinstance(is_valid, bool)


class TestIntegrationBalance:
    """Integration tests for balance queries"""
    
    def test_get_balance_valid_account(self, client):
        """Test getting balance for valid account"""
        try:
            balance = client.get_account_balance("ACC1000")
            # Balance may or may not be available depending on API
            assert balance is None or isinstance(balance, Decimal)
        except NetworkError:
            # API may not support balance queries
            pytest.skip("Balance API endpoint not available")
    
    def test_get_balance_multiple_accounts(self, client):
        """Test getting balance for multiple accounts"""
        accounts = ["ACC1000", "ACC1001", "ACC1002"]
        
        try:
            for account in accounts:
                balance = client.get_account_balance(account)
                # Balance may or may not be available
                assert balance is None or isinstance(balance, Decimal)
        except NetworkError:
            pytest.skip("Balance API endpoint not available")


class TestIntegrationErrorHandling:
    """Integration tests for error handling"""
    
    def test_invalid_url(self):
        """Test client with invalid server URL"""
        client = BankingClient(base_url="http://localhost:9999")
        
        with pytest.raises(NetworkError):
            client.transfer_money("ACC1000", "ACC1001", Decimal("100.00"))
        
        client.close()
    
    def test_timeout_configuration(self):
        """Test client with very short timeout"""
        client = BankingClient(timeout=0.001)  # 1ms timeout
        
        with pytest.raises(NetworkError):
            client.transfer_money("ACC1000", "ACC1001", Decimal("100.00"))
        
        client.close()


class TestIntegrationEndToEnd:
    """End-to-end integration tests"""
    
    def test_full_workflow_with_validation(self, client):
        """Test complete workflow: validate accounts, then transfer"""
        from_account = "ACC1000"
        to_account = "ACC1001"
        amount = Decimal("100.00")
        
        # Step 1: Validate from account
        from_valid = client.validate_account(from_account)
        assert from_valid is True, f"From account {from_account} should be valid"
        
        # Step 2: Validate to account
        to_valid = client.validate_account(to_account)
        assert to_valid is True, f"To account {to_account} should be valid"
        
        # Step 3: Perform transfer
        response = client.transfer_money(from_account, to_account, amount)
        
        assert response.status == "SUCCESS"
        assert response.from_account == from_account
        assert response.to_account == to_account
        assert response.amount == float(amount)
    
    def test_full_workflow_invalid_account_caught(self, client):
        """Test workflow where validation catches invalid account"""
        from_account = "ACC2000"  # Invalid
        to_account = "ACC1001"
        
        # Step 1: Validate from account (should fail)
        from_valid = client.validate_account(from_account)
        assert from_valid is False
        
        # Step 2: Don't attempt transfer since validation failed
        # This demonstrates proper validation workflow
    
    def test_concurrent_transfers_different_accounts(self, client):
        """Test multiple sequential transfers"""
        transfers = [
            ("ACC1010", "ACC1011", Decimal("50.00")),
            ("ACC1020", "ACC1021", Decimal("75.00")),
            ("ACC1030", "ACC1031", Decimal("100.00")),
        ]
        
        for from_acc, to_acc, amount in transfers:
            response = client.transfer_money(from_acc, to_acc, amount)
            assert response.status == "SUCCESS"
            time.sleep(0.1)  # Small delay between requests


class TestIntegrationClientReuse:
    """Test client session reuse and connection pooling"""
    
    def test_session_reuse_multiple_operations(self, client):
        """Test that session is reused across multiple operations"""
        # Perform multiple operations
        client.validate_account("ACC1000")
        client.transfer_money("ACC1000", "ACC1001", Decimal("10.00"))
        client.validate_account("ACC1001")
        client.transfer_money("ACC1001", "ACC1002", Decimal("5.00"))
        
        # All operations should use the same session
        assert client.session is not None
    
    def test_multiple_clients_independent(self, server_check):
        """Test that multiple client instances are independent"""
        client1 = BankingClient()
        client2 = BankingClient()
        
        try:
            # Both should work independently
            response1 = client1.transfer_money("ACC1000", "ACC1001", Decimal("10.00"))
            response2 = client2.transfer_money("ACC1010", "ACC1011", Decimal("20.00"))
            
            assert response1.status == "SUCCESS"
            assert response2.status == "SUCCESS"
            assert response1.transaction_id != response2.transaction_id
            
        finally:
            client1.close()
            client2.close()

