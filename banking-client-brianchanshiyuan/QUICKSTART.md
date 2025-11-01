# 🚀 Quick Start Guide

Get up and running with the Modern Banking Client in 2 minutes!

---

## ⚡ Super Quick Start

```bash
# 1. Install dependencies
pip install requests

# 2. Run a transfer
python banking_client.py ACC1000 ACC1001 100.00
```

**That's it!** 🎉

---

## 📋 Prerequisites Checklist

- ✅ Python 3.8 or higher installed
- ✅ Banking API server running on http://localhost:8123
- ✅ `requests` library installed

---

## 🔧 Setup Steps

### 1. Start the Banking Server

**Option A - Using Docker (Recommended):**
```bash
docker run -d -p 8123:8123 singhacksbjb/sidequest-server:latest
```

**Option B - Using Java:**
```bash
cd server
java -jar core-banking-api.jar
```

### 2. Verify Server is Running

```bash
curl http://localhost:8123/accounts/validate/ACC1000
```

Expected response:
```json
{"valid": true, "accountId": "ACC1000"}
```

### 3. Install Python Dependencies

```bash
cd submissions/sjace
pip install -r requirements.txt
```

Or just install requests:
```bash
pip install requests
```

---

## 🎯 Basic Usage

### Simple Transfer

```bash
python banking_client.py ACC1000 ACC1001 100.00
```

### Transfer with Validation

```bash
python banking_client.py ACC1000 ACC1001 100.00 --validate
```

### See All Options

```bash
python banking_client.py --help
```

---

## 🧪 Test the Examples

Run the comprehensive examples:

```bash
python example_usage.py
```

This will demonstrate:
- ✅ Basic transfers
- ✅ Account validation
- ✅ Error handling
- ✅ Multiple transfers
- ✅ Custom configuration
- ✅ And more!

---

## 🐛 Troubleshooting

### Problem: "Connection refused"
**Solution:** Make sure the banking server is running
```bash
# Check if server is running
curl http://localhost:8123/accounts/validate/ACC1000

# If not, start it:
docker run -d -p 8123:8123 singhacksbjb/sidequest-server:latest
```

### Problem: "ModuleNotFoundError: No module named 'requests'"
**Solution:** Install the requests library
```bash
pip install requests
```

### Problem: "Transfer failed"
**Solution:** Check if you're using valid account numbers
- Valid accounts: ACC1000-ACC1099
- Invalid accounts: ACC2000-ACC2049 (will fail)

---

## 📖 Next Steps

1. ✅ Read [README.md](README.md) for comprehensive documentation
2. ✅ Check [MODERNIZATION.md](MODERNIZATION.md) for before/after comparison
3. ✅ Run [example_usage.py](example_usage.py) for code examples
4. ✅ Explore the [banking_client.py](banking_client.py) source code

---

## 🎓 Quick Examples

### Example 1: Basic Transfer
```bash
python banking_client.py ACC1000 ACC1001 100.00
```

### Example 2: With Debug Logging
```bash
python banking_client.py ACC1000 ACC1001 100.00 --log-level DEBUG
```

### Example 3: Using Environment Variables
```bash
export BANKING_API_URL="http://localhost:8123"
export BANKING_LOG_LEVEL="INFO"
python banking_client.py ACC1000 ACC1001 100.00
```

### Example 4: Programmatic Usage
```python
from decimal import Decimal
from banking_client import BankingClient

client = BankingClient()
response = client.transfer_money("ACC1000", "ACC1001", Decimal("100.00"))
print(f"Transaction ID: {response.transaction_id}")
client.close()
```

---

## 💡 Pro Tips

1. **Use validation flag** to check accounts before transfer:
   ```bash
   python banking_client.py ACC1000 ACC1001 100.00 --validate
   ```

2. **Enable debug logging** to see detailed request/response:
   ```bash
   python banking_client.py ACC1000 ACC1001 100.00 --log-level DEBUG
   ```

3. **Use named arguments** for clarity:
   ```bash
   python banking_client.py --from ACC1000 --to ACC1001 --amount 100.00
   ```

4. **Check the Swagger UI** for API documentation:
   ```
   http://localhost:8123/swagger-ui.html
   ```

---

## 📊 Valid Test Accounts

Use these accounts for testing:

| Account Range | Status | Description |
|---------------|--------|-------------|
| ACC1000-ACC1099 | ✅ Valid | Can send/receive funds |
| ACC2000-ACC2049 | ❌ Invalid | Transfers will fail |
| Others | ❌ Non-existent | Will return errors |

### Example Valid Transfers
```bash
# These will work:
python banking_client.py ACC1000 ACC1001 100.00
python banking_client.py ACC1001 ACC1002 50.00
python banking_client.py ACC1010 ACC1020 250.50

# This will fail (invalid account):
python banking_client.py ACC2000 ACC1001 100.00
```

---

## ✅ Success Indicators

You should see output like this:

```
============================================================
Transfer Result:
============================================================
Transaction ID: a1b2c3d4-e5f6-7890-abcd-ef1234567890
Status:         SUCCESS
Message:        Transfer completed successfully
From Account:   ACC1000
To Account:     ACC1001
Amount:         $100.00
============================================================
```

---

## 🆘 Need Help?

1. Check [README.md](README.md) for full documentation
2. Review [example_usage.py](example_usage.py) for code samples
3. Read [MODERNIZATION.md](MODERNIZATION.md) for implementation details
4. Visit Swagger UI at http://localhost:8123/swagger-ui.html

---

**Happy Banking! 🏦✨**

