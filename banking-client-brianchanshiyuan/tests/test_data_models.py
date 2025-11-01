"""
Unit tests for data models and validation
"""

import pytest
from decimal import Decimal

import sys
from pathlib import Path

# Add parent directory to path to import banking_client
sys.path.insert(0, str(Path(__file__).parent.parent))

from banking_client import (
    TransferRequest,
    TransferResponse,
    TransactionStatus,
    ValidationError
)


class TestTransferRequest:
    """Test TransferRequest data class"""
    
    def test_create_valid_transfer_request(self):
        """Test creating a valid transfer request"""
        request = TransferRequest(
            from_account="ACC1000",
            to_account="ACC1001",
            amount=Decimal("100.00")
        )
        
        assert request.from_account == "ACC1000"
        assert request.to_account == "ACC1001"
        assert request.amount == Decimal("100.00")
    
    def test_to_dict_conversion(self):
        """Test converting request to dictionary"""
        request = TransferRequest(
            from_account="ACC1000",
            to_account="ACC1001",
            amount=Decimal("250.50")
        )
        
        result = request.to_dict()
        
        assert result["fromAccount"] == "ACC1000"
        assert result["toAccount"] == "ACC1001"
        assert result["amount"] == 250.50
        assert isinstance(result["amount"], float)
    
    def test_validate_valid_request(self):
        """Test validation passes for valid request"""
        request = TransferRequest(
            from_account="ACC1000",
            to_account="ACC1001",
            amount=Decimal("100.00")
        )
        
        # Should not raise any exception
        request.validate()
    
    def test_validate_empty_from_account(self):
        """Test validation fails for empty from_account"""
        request = TransferRequest(
            from_account="",
            to_account="ACC1001",
            amount=Decimal("100.00")
        )
        
        with pytest.raises(ValueError, match="from_account must be a non-empty string"):
            request.validate()
    
    def test_validate_empty_to_account(self):
        """Test validation fails for empty to_account"""
        request = TransferRequest(
            from_account="ACC1000",
            to_account="",
            amount=Decimal("100.00")
        )
        
        with pytest.raises(ValueError, match="to_account must be a non-empty string"):
            request.validate()
    
    def test_validate_zero_amount(self):
        """Test validation fails for zero amount"""
        request = TransferRequest(
            from_account="ACC1000",
            to_account="ACC1001",
            amount=Decimal("0")
        )
        
        with pytest.raises(ValueError, match="amount must be greater than zero"):
            request.validate()
    
    def test_validate_negative_amount(self):
        """Test validation fails for negative amount"""
        request = TransferRequest(
            from_account="ACC1000",
            to_account="ACC1001",
            amount=Decimal("-50.00")
        )
        
        with pytest.raises(ValueError, match="amount must be greater than zero"):
            request.validate()
    
    def test_validate_none_from_account(self):
        """Test validation fails for None from_account"""
        request = TransferRequest(
            from_account=None,
            to_account="ACC1001",
            amount=Decimal("100.00")
        )
        
        with pytest.raises(ValueError):
            request.validate()


class TestTransferResponse:
    """Test TransferResponse data class"""
    
    def test_create_transfer_response(self):
        """Test creating a transfer response"""
        response = TransferResponse(
            transaction_id="tx123",
            status="SUCCESS",
            message="Transfer completed",
            from_account="ACC1000",
            to_account="ACC1001",
            amount=100.00
        )
        
        assert response.transaction_id == "tx123"
        assert response.status == "SUCCESS"
        assert response.message == "Transfer completed"
        assert response.from_account == "ACC1000"
        assert response.to_account == "ACC1001"
        assert response.amount == 100.00
    
    def test_from_dict_complete_data(self):
        """Test creating response from complete dictionary"""
        data = {
            "transactionId": "tx456",
            "status": "SUCCESS",
            "message": "Transfer successful",
            "fromAccount": "ACC1000",
            "toAccount": "ACC1001",
            "amount": 250.50
        }
        
        response = TransferResponse.from_dict(data)
        
        assert response.transaction_id == "tx456"
        assert response.status == "SUCCESS"
        assert response.message == "Transfer successful"
        assert response.from_account == "ACC1000"
        assert response.to_account == "ACC1001"
        assert response.amount == 250.50
    
    def test_from_dict_missing_fields(self):
        """Test creating response from incomplete dictionary (uses defaults)"""
        data = {
            "transactionId": "tx789"
        }
        
        response = TransferResponse.from_dict(data)
        
        assert response.transaction_id == "tx789"
        assert response.status == "UNKNOWN"
        assert response.message == ""
        assert response.from_account == ""
        assert response.to_account == ""
        assert response.amount == 0.0
    
    def test_from_dict_empty(self):
        """Test creating response from empty dictionary"""
        response = TransferResponse.from_dict({})
        
        assert response.transaction_id == ""
        assert response.status == "UNKNOWN"
        assert response.message == ""
        assert response.from_account == ""
        assert response.to_account == ""
        assert response.amount == 0.0


class TestTransactionStatus:
    """Test TransactionStatus enum"""
    
    def test_status_values(self):
        """Test all status enum values"""
        assert TransactionStatus.SUCCESS.value == "SUCCESS"
        assert TransactionStatus.FAILED.value == "FAILED"
        assert TransactionStatus.PENDING.value == "PENDING"
        assert TransactionStatus.ERROR.value == "ERROR"
    
    def test_status_comparison(self):
        """Test status comparison"""
        status = TransactionStatus.SUCCESS
        assert status == TransactionStatus.SUCCESS
        assert status != TransactionStatus.FAILED
        assert status.value == "SUCCESS"

