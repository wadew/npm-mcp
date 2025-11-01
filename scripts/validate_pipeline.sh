#!/bin/bash
# GitLab CI/CD Pipeline Validation Script
# Run this locally to simulate the CI pipeline
# Usage: ./scripts/validate_pipeline.sh

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_step() {
    echo -e "${BLUE}==>${NC} $1"
}

print_success() {
    echo -e "${GREEN}✅${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠️${NC}  $1"
}

print_error() {
    echo -e "${RED}❌${NC} $1"
}

# Check prerequisites
print_step "Checking prerequisites..."

if ! command -v uv &> /dev/null; then
    print_error "uv not found. Install with: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi
print_success "uv found: $(uv --version)"

if ! command -v python3 &> /dev/null; then
    print_error "python3 not found"
    exit 1
fi
print_success "Python found: $(python3 --version)"

# Install dependencies
print_step "Installing dependencies..."
uv sync --all-extras
print_success "Dependencies installed"

# Stage 1: Testing
echo ""
print_step "Stage 1: Running tests with coverage..."
export PYTEST_ARGS="-ra --strict-markers --strict-config"
export COVERAGE_MIN=80

if uv run pytest $PYTEST_ARGS --cov=src/npm_mcp --cov-report=term-missing:skip-covered --cov-report=xml --cov-report=html; then
    print_success "Tests passed"
else
    print_error "Tests failed"
    exit 1
fi

# Check coverage threshold
print_step "Checking coverage threshold (minimum ${COVERAGE_MIN}%)..."
if uv run coverage report --fail-under=${COVERAGE_MIN}; then
    print_success "Coverage threshold met"
else
    print_error "Coverage below ${COVERAGE_MIN}%"
    exit 1
fi

# Stage 2: Linting
echo ""
print_step "Stage 2: Running linting..."

# Install ruff if needed
if ! uv tool list | grep -q ruff; then
    print_step "Installing ruff tool..."
    uv tool install ruff
fi

# Ruff linting
print_step "Running ruff linting..."
if uv tool run ruff check . --output-format=full; then
    print_success "Ruff linting passed"
else
    print_warning "Ruff linting found issues (use 'ruff check --fix .' to auto-fix)"
    # Don't exit, continue with other checks
fi

# Ruff formatting
print_step "Running ruff format check..."
if uv tool run ruff format --check .; then
    print_success "Ruff formatting passed"
else
    print_warning "Ruff formatting issues found (use 'ruff format .' to fix)"
    # Don't exit, continue with other checks
fi

# MyPy type checking
print_step "Running mypy type checking..."
if uv run mypy src/ --no-error-summary; then
    print_success "MyPy type checking passed"
else
    print_warning "MyPy found type issues (informational only)"
    # Don't exit, mypy is informational
fi

# Stage 3: Security
echo ""
print_step "Stage 3: Running security checks..."

# Hardcoded credentials check
print_step "Scanning for hardcoded credentials..."
FOUND=0

if command -v rg &> /dev/null; then
    # Use ripgrep if available
    if rg -i 'password\s*=\s*["'"'"'][^"'"'"']{3,}["'"'"']' src/ --no-heading --line-number 2>/dev/null; then
        print_warning "Potential hardcoded password found"
        FOUND=1
    fi

    if rg -i 'api[_-]?key\s*=\s*["'"'"'][^"'"'"']{10,}["'"'"']' src/ --no-heading --line-number 2>/dev/null; then
        print_warning "Potential hardcoded API key found"
        FOUND=1
    fi

    if rg -i 'token\s*=\s*["'"'"'][^"'"'"']{10,}["'"'"']' src/ --no-heading --line-number 2>/dev/null; then
        print_warning "Potential hardcoded token found"
        FOUND=1
    fi

    if rg -i 'secret\s*=\s*["'"'"'][^"'"'"']{10,}["'"'"']' src/ --no-heading --line-number 2>/dev/null; then
        print_warning "Potential hardcoded secret found"
        FOUND=1
    fi

    if rg -i 'BEGIN (RSA |EC )?PRIVATE KEY' src/ --no-heading --line-number 2>/dev/null; then
        print_warning "Potential private key found"
        FOUND=1
    fi

    if [ $FOUND -eq 0 ]; then
        print_success "No hardcoded credentials detected"
    else
        print_error "Hardcoded credentials found in source code"
        exit 1
    fi
else
    print_warning "ripgrep not found, skipping credential scan (install with: brew install ripgrep)"
fi

# pip-audit (if available)
if command -v pip-audit &> /dev/null; then
    print_step "Running pip-audit dependency scan..."
    if pip-audit --format=markdown; then
        print_success "No known vulnerabilities in dependencies"
    else
        print_warning "Vulnerabilities found (see output above)"
        # Don't exit, vulnerabilities are informational
    fi
else
    print_warning "pip-audit not found, skipping (install with: pip install pip-audit)"
fi

# Bandit (if available)
if command -v bandit &> /dev/null; then
    print_step "Running Bandit security analysis..."
    if bandit -r src/ -f screen; then
        print_success "Bandit security analysis passed"
    else
        print_warning "Bandit found security issues (informational)"
        # Don't exit, bandit is informational
    fi
else
    print_warning "bandit not found, skipping (install with: pip install bandit[toml])"
fi

# Summary
echo ""
echo "=========================================="
print_success "Pipeline validation completed!"
echo "=========================================="
echo ""
echo "Results:"
echo "  ✅ Tests passed with ${COVERAGE_MIN}%+ coverage"
echo "  ✅ Linting completed (check warnings above)"
echo "  ✅ Security scans completed (check warnings above)"
echo ""
echo "Next steps:"
echo "  1. Fix any warnings/issues reported above"
echo "  2. Review coverage report: open htmlcov/index.html"
echo "  3. Commit and push to trigger GitLab CI/CD pipeline"
echo ""
