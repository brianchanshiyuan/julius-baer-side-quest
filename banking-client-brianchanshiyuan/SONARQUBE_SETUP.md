# 🔍 SonarQube Integration Guide

This guide explains how to set up and use SonarQube for continuous code quality inspection of the Banking Client project.

---

## 📋 Table of Contents

1. [What is SonarQube?](#what-is-sonarqube)
2. [Prerequisites](#prerequisites)
3. [Installation Options](#installation-options)
4. [Configuration](#configuration)
5. [Running Analysis](#running-analysis)
6. [Integration with CI/CD](#integration-with-cicd)
7. [Understanding Results](#understanding-results)
8. [Troubleshooting](#troubleshooting)

---

## 🎯 What is SonarQube?

SonarQube is an open-source platform for continuous inspection of code quality. It performs automatic reviews with static analysis to detect:

- **🐛 Bugs**: Coding errors that can lead to unexpected behavior
- **🔒 Security Vulnerabilities**: Security issues and weaknesses
- **💩 Code Smells**: Maintainability issues and bad practices
- **📊 Code Coverage**: Test coverage metrics
- **📈 Code Duplication**: Repeated code blocks
- **📏 Complexity**: Cyclomatic complexity and maintainability

---

## ✅ Prerequisites

### Required
- **Python 3.8+**
- **pip** or **uv** (Python package manager - uv is 10-100x faster!)
- **Project dependencies** (run `pip install -r requirements.txt` or `uv pip install -r requirements.txt`)

### For SonarQube Analysis (choose one)
- **Option A**: SonarQube Scanner CLI (native)
- **Option B**: Docker
- **Option C**: SonarCloud (cloud-based, no local installation)

---

## 🚀 Installation Options

### Option 1: Local SonarQube Server (Recommended for Development)

#### Step 1: Install SonarQube Server

**Using Docker (Easiest):**
```bash
# Pull and run SonarQube in Docker
docker run -d --name sonarqube \
  -p 9000:9000 \
  sonarqube:latest
```

**Using Homebrew (macOS):**
```bash
brew install sonarqube
brew services start sonarqube
```

**Using apt (Ubuntu/Debian):**
```bash
# Install Java (required for SonarQube)
sudo apt install openjdk-11-jdk

# Download and extract SonarQube
wget https://binaries.sonarsource.com/Distribution/sonarqube/sonarqube-9.9.0.65466.zip
unzip sonarqube-9.9.0.65466.zip
cd sonarqube-9.9.0.65466/bin/linux-x86-64
./sonar.sh start
```

#### Step 2: Access SonarQube Web Interface

1. Open browser: http://localhost:9000
2. Default credentials: `admin` / `admin`
3. Change password when prompted

#### Step 3: Generate Authentication Token

1. Click on your profile (top right) → **My Account**
2. Go to **Security** tab
3. Generate a new token
4. Save the token securely

```bash
# Set token as environment variable
export SONAR_TOKEN='your-generated-token-here'
```

#### Step 4: Install SonarQube Scanner

**macOS:**
```bash
brew install sonar-scanner
```

**Ubuntu/Debian:**
```bash
sudo apt install sonar-scanner
```

**Windows:**
```bash
choco install sonarscanner
```

**Manual Installation:**
```bash
# Download from https://docs.sonarqube.org/latest/analysis/scan/sonarscanner/
# Extract and add to PATH
```

---

### Option 2: SonarCloud (Cloud-Based)

SonarCloud is a free service for open-source projects.

#### Step 1: Sign Up
1. Visit https://sonarcloud.io
2. Sign in with GitHub/Bitbucket/GitLab account

#### Step 2: Create Organization
1. Create or import your organization
2. Note your organization key

#### Step 3: Create Project
1. Import repository or create manual project
2. Note your project key

#### Step 4: Configure
Update `sonar-project.properties`:
```properties
sonar.host.url=https://sonarcloud.io
sonar.organization=your-organization-key
sonar.projectKey=your-project-key
sonar.login=${env.SONAR_TOKEN}
```

Generate token from https://sonarcloud.io/account/security/

```bash
export SONAR_TOKEN='your-sonarcloud-token'
```

---

### Option 3: Docker Scanner Only (No Server Installation)

If you have a remote SonarQube server or SonarCloud, you only need Docker:

```bash
# No local server needed, just Docker for scanning
docker run --rm \
  -e SONAR_HOST_URL="https://your-sonarqube-server.com" \
  -e SONAR_TOKEN="your-token" \
  -v "$(pwd):/usr/src" \
  sonarsource/sonar-scanner-cli
```

---

## ⚙️ Configuration

The project includes a pre-configured `sonar-project.properties` file:

```properties
# Key settings
sonar.projectKey=julius-baer-banking-client
sonar.projectName=Julius Baer Banking Client
sonar.projectVersion=1.0

# Source paths
sonar.sources=.
sonar.tests=tests

# Exclusions
sonar.exclusions=**/__pycache__/**,**/*.pyc,**/venv/**

# Coverage reports
sonar.python.coverage.reportPaths=coverage.xml
sonar.python.xunit.reportPath=test-results.xml
```

### Customization

Edit `sonar-project.properties` to customize:

```properties
# Change project details
sonar.projectName=My Custom Banking Client
sonar.projectVersion=2.0

# Add more exclusions
sonar.exclusions=**/__pycache__/**,**/temp/**,**/old/**

# Adjust coverage thresholds
sonar.coverage.exclusions=tests/**,scripts/**
```

---

## 🏃 Running Analysis

### Quick Start (Automated Script)

```bash
# Make script executable
chmod +x run_sonar_scan.sh

# Run full analysis
./run_sonar_scan.sh
```

The script will:
1. ✅ Install dependencies (automatically uses UV if available for 10-100x faster installs!)
2. ✅ Run tests with coverage
3. ✅ Run linters (flake8, mypy, black)
4. ✅ Execute SonarQube scan
5. ✅ Display results

> **💡 Pro Tip:** Install [UV](https://github.com/astral-sh/uv) for ultra-fast package management:
> ```bash
> curl -LsSf https://astral.sh/uv/install.sh | sh
> ```
> The script automatically detects and uses UV when available! See `SONARQUBE_UV_QUICKSTART.md` for details.

### Manual Steps

#### Step 1: Run Tests with Coverage
```bash
# Generate coverage report
pytest --cov=. --cov-report=xml --junit-xml=test-results.xml -v
```

#### Step 2: Run SonarQube Scanner
```bash
# With native scanner
sonar-scanner \
  -Dsonar.host.url=http://localhost:9000 \
  -Dsonar.login=$SONAR_TOKEN

# Or with Docker
docker run --rm \
  -e SONAR_HOST_URL="http://localhost:9000" \
  -e SONAR_TOKEN="$SONAR_TOKEN" \
  -v "$(pwd):/usr/src" \
  --network host \
  sonarsource/sonar-scanner-cli
```

### Environment Variables

```bash
# Required for authenticated servers
export SONAR_TOKEN='your-token-here'

# Optional: Custom server URL (default: http://localhost:9000)
export SONAR_HOST_URL='https://your-sonarqube-server.com'

# For SonarCloud
export SONAR_HOST_URL='https://sonarcloud.io'
export SONAR_ORGANIZATION='your-org-key'
```

---

## 🔄 Integration with CI/CD

### GitHub Actions

Create `.github/workflows/sonarqube.yml`:

```yaml
name: SonarQube Analysis

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  sonarqube:
    name: SonarQube Scan
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
      with:
        fetch-depth: 0  # Shallow clones should be disabled for better analysis
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        cd submissions/sjace
        pip install -r requirements.txt
    
    - name: Run tests with coverage
      run: |
        cd submissions/sjace
        pytest --cov=. --cov-report=xml --junit-xml=test-results.xml
    
    - name: SonarQube Scan
      uses: sonarsource/sonarqube-scan-action@master
      env:
        SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
        SONAR_HOST_URL: ${{ secrets.SONAR_HOST_URL }}
      with:
        projectBaseDir: submissions/sjace
    
    - name: SonarQube Quality Gate Check
      uses: sonarsource/sonarqube-quality-gate-action@master
      timeout-minutes: 5
      env:
        SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
```

### GitLab CI

Create `.gitlab-ci.yml`:

```yaml
sonarqube:
  image: python:3.11
  variables:
    SONAR_HOST_URL: "http://your-sonarqube-server.com"
  script:
    - cd submissions/sjace
    - pip install -r requirements.txt
    - pytest --cov=. --cov-report=xml
    - |
      docker run --rm \
        -e SONAR_HOST_URL="$SONAR_HOST_URL" \
        -e SONAR_TOKEN="$SONAR_TOKEN" \
        -v "$(pwd):/usr/src" \
        sonarsource/sonar-scanner-cli
  only:
    - main
    - merge_requests
```

---

## 📊 Understanding Results

### Accessing the Dashboard

After analysis, visit:
- **Local**: http://localhost:9000/dashboard?id=julius-baer-banking-client
- **SonarCloud**: https://sonarcloud.io/dashboard?id=your-project-key

### Key Metrics

#### 1. **Reliability (Bugs)**
- **A**: 0 bugs
- **B**: at least 1 minor bug
- **C**: at least 1 major bug
- **D**: at least 1 critical bug
- **E**: at least 1 blocker bug

#### 2. **Security (Vulnerabilities)**
- Same rating system as Reliability
- Also includes Security Hotspots (code requiring security review)

#### 3. **Maintainability (Code Smells)**
- **A**: < 5% technical debt ratio
- **B**: 6-10%
- **C**: 11-20%
- **D**: 21-50%
- **E**: > 50%

#### 4. **Coverage**
- Percentage of code covered by tests
- Target: > 80% is considered good

#### 5. **Duplications**
- Percentage of duplicated code blocks
- Target: < 3% is ideal

### Quality Gate

Default Quality Gate conditions:
- ✅ Coverage > 80%
- ✅ Duplicated Lines < 3%
- ✅ Maintainability Rating = A
- ✅ Reliability Rating = A
- ✅ Security Rating = A

---

## 🐛 Troubleshooting

### Issue: "sonar-scanner: command not found"

**Solution 1**: Install sonar-scanner
```bash
# macOS
brew install sonar-scanner

# Ubuntu
sudo apt install sonar-scanner
```

**Solution 2**: Use Docker
```bash
docker run --rm -v "$(pwd):/usr/src" sonarsource/sonar-scanner-cli
```

---

### Issue: "Connection refused to localhost:9000"

**Problem**: SonarQube server not running

**Solution**:
```bash
# Start SonarQube with Docker
docker start sonarqube

# Or start service
brew services start sonarqube  # macOS
sudo systemctl start sonarqube  # Linux
```

---

### Issue: "Unauthorized: Invalid or missing authentication token"

**Problem**: SONAR_TOKEN not set or invalid

**Solution**:
```bash
# Generate new token in SonarQube UI
# Profile → Security → Generate Token

# Set token
export SONAR_TOKEN='your-new-token'
```

---

### Issue: "Coverage report not found"

**Problem**: Tests not run before analysis

**Solution**:
```bash
# Run tests with coverage first
pytest --cov=. --cov-report=xml

# Then run sonar scanner
sonar-scanner
```

---

### Issue: Analysis fails with "OutOfMemoryError"

**Problem**: Insufficient memory for analysis

**Solution**:
```bash
# Increase heap size
export SONAR_SCANNER_OPTS="-Xmx2048m"
sonar-scanner
```

---

### Issue: Python version not detected

**Problem**: Python version mismatch

**Solution**:
Edit `sonar-project.properties`:
```properties
sonar.python.version=3.8,3.9,3.10,3.11
```

---

## 📈 Best Practices

### 1. Run Before Every Commit
```bash
# Add to pre-commit hook
./run_sonar_scan.sh
```

### 2. Monitor Quality Gate
- Ensure Quality Gate passes before merging PRs
- Set up notifications for failed quality gates

### 3. Fix Issues Promptly
- Address blocker and critical issues immediately
- Schedule major/minor issues in sprints

### 4. Track Metrics Over Time
- Monitor trends in SonarQube dashboard
- Set goals for improving metrics

### 5. Customize Rules
- Disable irrelevant rules for your project
- Add project-specific rules if needed

---

## 🔗 Useful Links

- **SonarQube Documentation**: https://docs.sonarqube.org/
- **SonarCloud**: https://sonarcloud.io
- **Python Analysis**: https://docs.sonarqube.org/latest/analysis/languages/python/
- **Quality Gates**: https://docs.sonarqube.org/latest/user-guide/quality-gates/
- **Scanner CLI**: https://docs.sonarqube.org/latest/analysis/scan/sonarscanner/

---

## 🎓 Summary

You now have:
- ✅ SonarQube configuration (`sonar-project.properties`)
- ✅ Automated scan script (`run_sonar_scan.sh`)
- ✅ Coverage and test reporting
- ✅ CI/CD integration examples
- ✅ Complete documentation

**Next Steps:**
1. Install SonarQube (local or use SonarCloud)
2. Run `./run_sonar_scan.sh`
3. Review results in SonarQube dashboard
4. Fix identified issues
5. Integrate into your CI/CD pipeline

---

**Happy Code Quality Analysis! 🚀**

