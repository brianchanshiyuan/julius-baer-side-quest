#!/usr/bin/env python3
"""
Modern Banking Client - Modernized from Python 2.7 Legacy Code
================================================================

This module provides a modern, Python 3.x banking client for interacting
with the Core Banking API. It demonstrates best practices including:
- Type hints and comprehensive documentation
- Modern requests library with proper error handling
- Structured logging with configurable levels
- Configuration management via environment variables
- JWT authentication support
- Retry logic with exponential backoff
- Input validation and sanitization

Author: sjace
Python Version: 3.8+
"""

import logging
import os
import sys
import time
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Dict, Optional, Any
from urllib.parse import urljoin

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# ============================================================================
# Configuration Management
# ============================================================================

class Config:
    """
    Configuration management using environment variables with sensible defaults.
    
    Environment Variables:
        BANKING_API_URL: Base URL for the banking API (default: http://localhost:8123)
        BANKING_API_TIMEOUT: Request timeout in seconds (default: 30)
        BANKING_LOG_LEVEL: Logging level (default: INFO)
        BANKING_MAX_RETRIES: Maximum number of retry attempts (default: 3)
    """
    
    BASE_URL: str = os.getenv("BANKING_API_URL", "http://localhost:8123")
    TIMEOUT: int = int(os.getenv("BANKING_API_TIMEOUT", "30"))
    LOG_LEVEL: str = os.getenv("BANKING_LOG_LEVEL", "INFO")
    MAX_RETRIES: int = int(os.getenv("BANKING_MAX_RETRIES", "3"))
    
    # JWT Authentication (optional)
    JWT_TOKEN: Optional[str] = os.getenv("BANKING_JWT_TOKEN")


# ============================================================================
# Logging Configuration
# ============================================================================

def setup_logging(level: str = Config.LOG_LEVEL) -> logging.Logger:
    """
    Configure structured logging with custom formatting.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        
    Returns:
        Configured logger instance
    """
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    logger = logging.getLogger(__name__)
    return logger


logger = setup_logging()


# ============================================================================
# Data Models
# ============================================================================

class TransactionStatus(Enum):
    """Enumeration of possible transaction statuses."""
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    PENDING = "PENDING"
    ERROR = "ERROR"


@dataclass
class TransferRequest:
    """
    Data class representing a transfer request.
    
    Attributes:
        from_account: Source account identifier
        to_account: Destination account identifier
        amount: Transfer amount (uses Decimal for precision)
    """
    from_account: str
    to_account: str
    amount: Decimal
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "fromAccount": self.from_account,
            "toAccount": self.to_account,
            "amount": float(self.amount)
        }
    
    def validate(self) -> None:
        """
        Validate transfer request data.
        
        Raises:
            ValueError: If validation fails
        """
        if not self.from_account or not isinstance(self.from_account, str):
            raise ValueError("from_account must be a non-empty string")
        
        if not self.to_account or not isinstance(self.to_account, str):
            raise ValueError("to_account must be a non-empty string")
        
        if self.amount <= 0:
            raise ValueError("amount must be greater than zero")
        
        logger.debug(f"Validated transfer request: {self}")


@dataclass
class TransferResponse:
    """
    Data class representing a transfer response.
    
    Attributes:
        transaction_id: Unique transaction identifier
        status: Transaction status
        message: Human-readable message
        from_account: Source account identifier
        to_account: Destination account identifier
        amount: Transfer amount
    """
    transaction_id: str
    status: str
    message: str
    from_account: str
    to_account: str
    amount: float
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TransferResponse':
        """Create instance from API response dictionary."""
        return cls(
            transaction_id=data.get("transactionId", ""),
            status=data.get("status", "UNKNOWN"),
            message=data.get("message", ""),
            from_account=data.get("fromAccount", ""),
            to_account=data.get("toAccount", ""),
            amount=data.get("amount", 0.0)
        )


# ============================================================================
# Custom Exceptions
# ============================================================================

class BankingAPIError(Exception):
    """Base exception for banking API errors."""
    pass


class AuthenticationError(BankingAPIError):
    """Raised when authentication fails."""
    pass


class ValidationError(BankingAPIError):
    """Raised when input validation fails."""
    pass


class TransferError(BankingAPIError):
    """Raised when a transfer operation fails."""
    pass


class NetworkError(BankingAPIError):
    """Raised when network communication fails."""
    pass


# ============================================================================
# Modern Banking Client
# ============================================================================

class BankingClient:
    """
    Modern banking client with JWT authentication and retry logic.
    
    This client provides a clean interface for banking operations with:
    - Automatic retry with exponential backoff
    - Connection pooling for better performance
    - JWT token management
    - Comprehensive error handling
    - Request/response logging
    
    Example:
        >>> client = BankingClient()
        >>> response = client.transfer_money("ACC1000", "ACC1001", Decimal("100.00"))
        >>> print(f"Transaction ID: {response.transaction_id}")
    """
    
    def __init__(
        self,
        base_url: str = Config.BASE_URL,
        timeout: int = Config.TIMEOUT,
        jwt_token: Optional[str] = Config.JWT_TOKEN
    ):
        """
        Initialize the banking client.
        
        Args:
            base_url: Base URL for the banking API
            timeout: Request timeout in seconds
            jwt_token: JWT token for authentication (optional)
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.jwt_token = jwt_token
        self.session = self._create_session()
        
        logger.info(f"Initialized BankingClient with base_url={self.base_url}")
    
    def _create_session(self) -> requests.Session:
        """
        Create a requests session with retry logic and connection pooling.
        
        Returns:
            Configured requests session
        """
        session = requests.Session()
        
        # Configure retry strategy with exponential backoff
        retry_strategy = Retry(
            total=Config.MAX_RETRIES,
            backoff_factor=1,  # 1s, 2s, 4s delays
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "PUT", "DELETE", "OPTIONS", "TRACE", "POST"]
        )
        
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=10,
            pool_maxsize=20
        )
        
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set default headers
        session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "ModernBankingClient/1.0"
        })
        
        # Add JWT token if available
        if self.jwt_token:
            session.headers.update({
                "Authorization": f"Bearer {self.jwt_token}"
            })
            logger.debug("JWT token added to session headers")
        
        return session
    
    def authenticate(self, username: str, password: str) -> str:
        """
        Authenticate with the banking API and retrieve JWT token.
        
        Args:
            username: User's username
            password: User's password
            
        Returns:
            JWT token string
            
        Raises:
            AuthenticationError: If authentication fails
        """
        endpoint = "/authToken"
        url = urljoin(self.base_url, endpoint)
        
        payload = {
            "username": username,
            "password": password
        }
        
        try:
            logger.info(f"Authenticating user: {username}")
            response = self.session.post(
                url,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            data = response.json()
            token = data.get("token")
            
            if not token:
                raise AuthenticationError("No token received from server")
            
            self.jwt_token = token
            self.session.headers.update({
                "Authorization": f"Bearer {token}"
            })
            
            logger.info("Authentication successful")
            return token
            
        except requests.exceptions.HTTPError as e:
            logger.error(f"Authentication failed: {e}")
            raise AuthenticationError(f"Authentication failed: {e}") from e
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error during authentication: {e}")
            raise NetworkError(f"Network error: {e}") from e
    
    def transfer_money(
        self,
        from_account: str,
        to_account: str,
        amount: Decimal
    ) -> TransferResponse:
        """
        Transfer money between accounts.
        
        Args:
            from_account: Source account identifier (e.g., "ACC1000")
            to_account: Destination account identifier (e.g., "ACC1001")
            amount: Amount to transfer (Decimal for precision)
            
        Returns:
            TransferResponse object with transaction details
            
        Raises:
            ValidationError: If input validation fails
            TransferError: If the transfer operation fails
            NetworkError: If network communication fails
            
        Example:
            >>> client = BankingClient()
            >>> response = client.transfer_money("ACC1000", "ACC1001", Decimal("100.00"))
            >>> print(f"Status: {response.status}, Transaction ID: {response.transaction_id}")
        """
        # Create and validate transfer request
        transfer_request = TransferRequest(
            from_account=from_account,
            to_account=to_account,
            amount=amount
        )
        
        try:
            transfer_request.validate()
        except ValueError as e:
            logger.error(f"Validation error: {e}")
            raise ValidationError(str(e)) from e
        
        # Prepare API request
        endpoint = "/transfer"
        url = urljoin(self.base_url, endpoint)
        payload = transfer_request.to_dict()
        
        logger.info(f"Initiating transfer: {from_account} -> {to_account}, amount={amount}")
        logger.debug(f"Request payload: {payload}")
        
        try:
            # Send transfer request
            response = self.session.post(
                url,
                json=payload,
                timeout=self.timeout
            )
            
            # Log response details
            logger.debug(f"Response status: {response.status_code}")
            logger.debug(f"Response body: {response.text}")
            
            # Handle HTTP errors
            response.raise_for_status()
            
            # Parse response
            data = response.json()
            transfer_response = TransferResponse.from_dict(data)
            
            # Check transaction status
            if transfer_response.status == TransactionStatus.SUCCESS.value:
                logger.info(
                    f"Transfer successful! Transaction ID: {transfer_response.transaction_id}"
                )
            else:
                logger.warning(
                    f"Transfer completed with status: {transfer_response.status}"
                )
            
            return transfer_response
            
        except requests.exceptions.HTTPError as e:
            error_msg = f"Transfer failed with HTTP {e.response.status_code}"
            
            try:
                error_detail = e.response.json()
                error_msg = f"{error_msg}: {error_detail.get('message', str(e))}"
            except Exception:
                error_msg = f"{error_msg}: {str(e)}"
            
            logger.error(error_msg)
            raise TransferError(error_msg) from e
            
        except requests.exceptions.Timeout as e:
            error_msg = f"Request timed out after {self.timeout} seconds"
            logger.error(error_msg)
            raise NetworkError(error_msg) from e
            
        except requests.exceptions.ConnectionError as e:
            error_msg = f"Failed to connect to {self.base_url}"
            logger.error(error_msg)
            raise NetworkError(error_msg) from e
            
        except requests.exceptions.RequestException as e:
            error_msg = f"Network error during transfer: {str(e)}"
            logger.error(error_msg)
            raise NetworkError(error_msg) from e
            
        except ValueError as e:
            error_msg = f"Invalid JSON response: {str(e)}"
            logger.error(error_msg)
            raise TransferError(error_msg) from e
    
    def validate_account(self, account_id: str) -> bool:
        """
        Validate if an account exists and is active.
        
        Args:
            account_id: Account identifier to validate
            
        Returns:
            True if account is valid, False otherwise
            
        Raises:
            NetworkError: If network communication fails
        """
        endpoint = f"/accounts/validate/{account_id}"
        url = urljoin(self.base_url, endpoint)
        
        try:
            logger.info(f"Validating account: {account_id}")
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            is_valid = data.get("valid", False)
            
            logger.info(f"Account {account_id} validation result: {is_valid}")
            return is_valid
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error validating account: {e}")
            raise NetworkError(f"Account validation failed: {e}") from e
    
    def get_account_balance(self, account_id: str) -> Optional[Decimal]:
        """
        Get the balance of an account.
        
        Args:
            account_id: Account identifier
            
        Returns:
            Account balance as Decimal, or None if not available
            
        Raises:
            NetworkError: If network communication fails
        """
        endpoint = f"/accounts/balance/{account_id}"
        url = urljoin(self.base_url, endpoint)
        
        try:
            logger.info(f"Fetching balance for account: {account_id}")
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            balance = data.get("balance")
            
            if balance is not None:
                balance = Decimal(str(balance))
                logger.info(f"Account {account_id} balance: {balance}")
            
            return balance
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching balance: {e}")
            raise NetworkError(f"Balance fetch failed: {e}") from e
    
    def close(self) -> None:
        """Close the HTTP session and cleanup resources."""
        if self.session:
            self.session.close()
            logger.info("Banking client session closed")


# ============================================================================
# CLI Interface
# ============================================================================

def main() -> int:
    """
    Command-line interface for the banking client.
    
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Modern Banking Client - Transfer funds between accounts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s ACC1000 ACC1001 100.00
  %(prog)s ACC1000 ACC1001 250.50 --validate
  %(prog)s --from ACC1000 --to ACC1001 --amount 100.00 --log-level DEBUG
  
Environment Variables:
  BANKING_API_URL      Base URL for the banking API (default: http://localhost:8123)
  BANKING_API_TIMEOUT  Request timeout in seconds (default: 30)
  BANKING_LOG_LEVEL    Logging level (default: INFO)
        """
    )
    
    parser.add_argument(
        "from_account",
        nargs='?',
        help="Source account identifier (e.g., ACC1000)"
    )
    parser.add_argument(
        "to_account",
        nargs='?',
        help="Destination account identifier (e.g., ACC1001)"
    )
    parser.add_argument(
        "amount",
        nargs='?',
        type=float,
        help="Amount to transfer"
    )
    
    parser.add_argument(
        "--from",
        dest="from_flag",
        help="Source account identifier (alternative to positional arg)"
    )
    parser.add_argument(
        "--to",
        dest="to_flag",
        help="Destination account identifier (alternative to positional arg)"
    )
    parser.add_argument(
        "--amount",
        dest="amount_flag",
        type=float,
        help="Amount to transfer (alternative to positional arg)"
    )
    
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate accounts before transfer"
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default=Config.LOG_LEVEL,
        help="Set logging level"
    )
    parser.add_argument(
        "--url",
        default=Config.BASE_URL,
        help="Banking API base URL"
    )
    
    args = parser.parse_args()
    
    # Configure logging level
    global logger
    logger = setup_logging(args.log_level)
    
    # Determine accounts and amount (prioritize flags over positional)
    from_account = args.from_flag or args.from_account
    to_account = args.to_flag or args.to_account
    amount = args.amount_flag or args.amount
    
    if not all([from_account, to_account, amount]):
        parser.print_help()
        return 1
    
    try:
        # Initialize client
        client = BankingClient(base_url=args.url)
        
        # Optional: Validate accounts before transfer
        if args.validate:
            logger.info("Validating accounts before transfer...")
            
            if not client.validate_account(from_account):
                logger.error(f"Source account {from_account} is invalid")
                return 1
            
            if not client.validate_account(to_account):
                logger.error(f"Destination account {to_account} is invalid")
                return 1
            
            logger.info("Account validation successful")
        
        # Perform transfer
        response = client.transfer_money(
            from_account=from_account,
            to_account=to_account,
            amount=Decimal(str(amount))
        )
        
        # Display results
        print("\n" + "="*60)
        print("Transfer Result:")
        print("="*60)
        print(f"Transaction ID: {response.transaction_id}")
        print(f"Status:         {response.status}")
        print(f"Message:        {response.message}")
        print(f"From Account:   {response.from_account}")
        print(f"To Account:     {response.to_account}")
        print(f"Amount:         ${response.amount:.2f}")
        print("="*60 + "\n")
        
        # Close client
        client.close()
        
        return 0 if response.status == TransactionStatus.SUCCESS.value else 1
        
    except BankingAPIError as e:
        logger.error(f"Banking operation failed: {e}")
        print(f"\n❌ Error: {e}\n", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        print("\n⚠️  Operation cancelled\n", file=sys.stderr)
        return 1
    except Exception as e:
        logger.exception("Unexpected error occurred")
        print(f"\n❌ Unexpected error: {e}\n", file=sys.stderr)
        return 1


# ============================================================================
# Entry Point
# ============================================================================

if __name__ == "__main__":
    sys.exit(main())

