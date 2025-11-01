#!/usr/bin/env python3
"""
Example Usage of the Modern Banking Client
===========================================

This file demonstrates various ways to use the modernized banking client,
both programmatically and via the command line.

Make sure the banking API server is running before executing these examples:
    docker run -d -p 8123:8123 singhacksbjb/sidequest-server:latest
    
Or:
    cd server && java -jar core-banking-api.jar
"""

from decimal import Decimal
from banking_client import (
    BankingClient,
    TransferError,
    ValidationError,
    NetworkError,
    logger
)


def example_basic_transfer():
    """Example 1: Basic transfer operation"""
    print("\n" + "="*70)
    print("Example 1: Basic Transfer")
    print("="*70)
    
    client = BankingClient()
    
    try:
        response = client.transfer_money(
            from_account="ACC1000",
            to_account="ACC1001",
            amount=Decimal("100.00")
        )
        
        print(f"✅ Transfer Successful!")
        print(f"   Transaction ID: {response.transaction_id}")
        print(f"   Status: {response.status}")
        print(f"   Message: {response.message}")
        
    except TransferError as e:
        print(f"❌ Transfer failed: {e}")
    finally:
        client.close()


def example_with_validation():
    """Example 2: Transfer with account validation"""
    print("\n" + "="*70)
    print("Example 2: Transfer with Account Validation")
    print("="*70)
    
    client = BankingClient()
    
    from_account = "ACC1000"
    to_account = "ACC1001"
    amount = Decimal("250.50")
    
    try:
        # Validate accounts first
        print(f"Validating source account {from_account}...")
        if not client.validate_account(from_account):
            print(f"❌ Source account {from_account} is invalid")
            return
        
        print(f"✅ Source account valid")
        
        print(f"Validating destination account {to_account}...")
        if not client.validate_account(to_account):
            print(f"❌ Destination account {to_account} is invalid")
            return
        
        print(f"✅ Destination account valid")
        
        # Perform transfer
        print(f"\nTransferring ${amount} from {from_account} to {to_account}...")
        response = client.transfer_money(from_account, to_account, amount)
        
        print(f"\n✅ Transfer Successful!")
        print(f"   Transaction ID: {response.transaction_id}")
        print(f"   Amount: ${response.amount:.2f}")
        
    except (TransferError, ValidationError, NetworkError) as e:
        print(f"❌ Error: {e}")
    finally:
        client.close()


def example_error_handling():
    """Example 3: Error handling with invalid account"""
    print("\n" + "="*70)
    print("Example 3: Error Handling (Invalid Account)")
    print("="*70)
    
    client = BankingClient()
    
    try:
        # This should fail - ACC2000 is in the invalid range
        response = client.transfer_money(
            from_account="ACC2000",
            to_account="ACC1001",
            amount=Decimal("100.00")
        )
        
    except TransferError as e:
        print(f"✅ Error handled gracefully:")
        print(f"   {e}")
    except NetworkError as e:
        print(f"❌ Network error: {e}")
    finally:
        client.close()


def example_validation_error():
    """Example 4: Input validation error"""
    print("\n" + "="*70)
    print("Example 4: Input Validation (Negative Amount)")
    print("="*70)
    
    client = BankingClient()
    
    try:
        # This should fail validation - negative amount
        response = client.transfer_money(
            from_account="ACC1000",
            to_account="ACC1001",
            amount=Decimal("-50.00")  # Negative amount!
        )
        
    except ValidationError as e:
        print(f"✅ Validation error caught:")
        print(f"   {e}")
    except TransferError as e:
        print(f"❌ Transfer error: {e}")
    finally:
        client.close()


def example_multiple_transfers():
    """Example 5: Multiple transfers using same session"""
    print("\n" + "="*70)
    print("Example 5: Multiple Transfers (Session Reuse)")
    print("="*70)
    
    client = BankingClient()
    
    transfers = [
        ("ACC1000", "ACC1001", Decimal("50.00")),
        ("ACC1001", "ACC1002", Decimal("25.00")),
        ("ACC1002", "ACC1003", Decimal("10.00")),
    ]
    
    successful = 0
    failed = 0
    
    for from_acc, to_acc, amount in transfers:
        try:
            print(f"\nTransfer #{successful + failed + 1}: ${amount} from {from_acc} to {to_acc}")
            response = client.transfer_money(from_acc, to_acc, amount)
            print(f"✅ Success - Transaction ID: {response.transaction_id}")
            successful += 1
        except TransferError as e:
            print(f"❌ Failed: {e}")
            failed += 1
    
    print(f"\n{'='*70}")
    print(f"Summary: {successful} successful, {failed} failed")
    print(f"{'='*70}")
    
    client.close()


def example_with_custom_config():
    """Example 6: Using custom configuration"""
    print("\n" + "="*70)
    print("Example 6: Custom Configuration")
    print("="*70)
    
    # Create client with custom settings
    client = BankingClient(
        base_url="http://localhost:8123",
        timeout=60  # Longer timeout
    )
    
    try:
        response = client.transfer_money(
            from_account="ACC1000",
            to_account="ACC1001",
            amount=Decimal("100.00")
        )
        print(f"✅ Transfer successful with custom config")
        print(f"   Transaction ID: {response.transaction_id}")
        
    except TransferError as e:
        print(f"❌ Error: {e}")
    finally:
        client.close()


def example_balance_query():
    """Example 7: Query account balance (if supported)"""
    print("\n" + "="*70)
    print("Example 7: Account Balance Query")
    print("="*70)
    
    client = BankingClient()
    
    try:
        account_id = "ACC1000"
        print(f"Querying balance for account {account_id}...")
        
        balance = client.get_account_balance(account_id)
        
        if balance is not None:
            print(f"✅ Account Balance: ${balance:.2f}")
        else:
            print(f"⚠️  Balance information not available")
            
    except NetworkError as e:
        print(f"❌ Error querying balance: {e}")
    finally:
        client.close()


def show_cli_examples():
    """Display CLI usage examples"""
    print("\n" + "="*70)
    print("Command-Line Interface Examples")
    print("="*70)
    
    examples = [
        ("Basic transfer", "python banking_client.py ACC1000 ACC1001 100.00"),
        ("With validation", "python banking_client.py ACC1000 ACC1001 100.00 --validate"),
        ("Named arguments", "python banking_client.py --from ACC1000 --to ACC1001 --amount 250.50"),
        ("Debug logging", "python banking_client.py ACC1000 ACC1001 100.00 --log-level DEBUG"),
        ("Custom URL", "python banking_client.py ACC1000 ACC1001 100.00 --url http://localhost:8080"),
        ("Environment vars", "BANKING_LOG_LEVEL=DEBUG python banking_client.py ACC1000 ACC1001 100.00"),
    ]
    
    for description, command in examples:
        print(f"\n{description}:")
        print(f"  $ {command}")


def main():
    """Run all examples"""
    print("\n" + "🏦"*35)
    print(" "*20 + "MODERN BANKING CLIENT EXAMPLES")
    print("🏦"*35)
    
    # Programmatic API Examples
    try:
        example_basic_transfer()
        example_with_validation()
        example_error_handling()
        example_validation_error()
        example_multiple_transfers()
        example_with_custom_config()
        example_balance_query()
    except Exception as e:
        print(f"\n❌ Unexpected error in examples: {e}")
        print("Make sure the banking API server is running!")
        print("\nStart the server with:")
        print("  docker run -d -p 8123:8123 singhacksbjb/sidequest-server:latest")
        print("Or:")
        print("  cd server && java -jar core-banking-api.jar")
    
    # CLI Examples (informational)
    show_cli_examples()
    
    print("\n" + "="*70)
    print("Examples completed! Check README.md for more information.")
    print("="*70 + "\n")


if __name__ == "__main__":
    # Set log level for examples
    import os
    os.environ["BANKING_LOG_LEVEL"] = "INFO"
    
    # Run examples
    main()

