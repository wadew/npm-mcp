# GitLab CI/CD Pipeline Setup Guide

## Quick Start

The GitLab CI/CD pipeline is ready to use out of the box! It will run automatically on every commit and merge request.

### Test Locally Before Pushing

```bash
# Run the validation script (recommended)
./scripts/validate_pipeline.sh

# Or run individual checks
uv run pytest --cov=src/npm_mcp
uv tool run ruff check --fix .
uv run mypy src/
```

### What Happens on Push

1. **Testing** (3 parallel jobs): Python 3.11, 3.12, 3.13
2. **Linting** (2 parallel jobs): Ruff, MyPy
3. **Security** (6 parallel jobs): SAST, Secret Detection, Dependency Scanning, etc.

**Expected time**: 30-60 seconds with warm cache

## Pipeline Overview

```
┌─────────────────────────────────────────────────────────┐
│                   COMMIT/PUSH                            │
└─────────────────┬───────────────────────────────────────┘
                  │
       ┌──────────┴──────────┐
       │   WORKFLOW RULES    │
       │  - Merge Requests   │
       │  - Main Branch      │
       │  - Tags             │
       └──────────┬──────────┘
                  │
     ┌────────────┴────────────┐
     │                         │
┌────▼─────┐            ┌──────▼──────┐
│  STAGE 1 │            │  STAGE 2    │
│   TEST   │  Parallel  │   LINT      │
├──────────┤   ──────>  ├─────────────┤
│ py 3.11  │            │ ruff check  │
│ py 3.12  │            │ ruff format │
│ py 3.13  │            │ mypy types  │
└────┬─────┘            └──────┬──────┘
     │                         │
     └────────────┬────────────┘
                  │
            ┌─────▼──────┐
            │  STAGE 3   │
            │  SECURITY  │
            ├────────────┤
            │ SAST       │
            │ Secrets    │
            │ Dependencies│
            │ Credentials│
            │ pip-audit  │
            │ Bandit     │
            └─────┬──────┘
                  │
            ┌─────▼──────┐
            │  SUCCESS   │
            │  or FAIL   │
            └────────────┘
```

## Files Created

### 1. Pipeline Configuration
- **`.gitlab-ci.yml`** (467 lines) - Main pipeline definition
  - 13 jobs across 3 stages
  - Parallel execution optimized
  - Comprehensive caching

### 2. Tool Configuration
- **`.bandit`** (30 lines) - Bandit security scanner config
  - Exclusion paths
  - Severity settings

### 3. Documentation
- **`docs/CI_CD_PIPELINE.md`** (800+ lines) - Complete guide
  - Detailed documentation
  - Troubleshooting
  - Examples

- **`docs/CI_CD_QUICK_REFERENCE.md`** (400+ lines) - Quick reference
  - Common commands
  - Quick fixes
  - Common scenarios

- **`docs/PIPELINE_SUMMARY.md`** (500+ lines) - High-level overview
  - Architecture decisions
  - Metrics and KPIs
  - Comparison before/after

### 4. Validation Script
- **`scripts/validate_pipeline.sh`** (200 lines) - Local validation
  - Run all checks locally
  - Matches CI environment
  - Colored output

## Pipeline Jobs

### Stage 1: Test (Required)

#### test:py3.11 ✅ MUST PASS
- Primary Python version
- Runs full test suite
- Generates coverage reports
- Enforces 80% minimum coverage

#### test:py3.12 ⚠️ CAN FAIL
- Compatibility check
- Allows failure
- Informational

#### test:py3.13 ⚠️ CAN FAIL
- Compatibility check
- Allows failure
- Informational

### Stage 2: Lint (Required)

#### lint:ruff ✅ MUST PASS
- Code linting
- Format checking
- Auto-fixable issues
- GitLab Code Quality reports

#### lint:mypy ⚠️ CAN FAIL
- Static type checking
- Informational
- JUnit reports

### Stage 3: Security

#### GitLab-Managed Scanners

**semgrep-sast** 🔒
- SAST (Static Application Security Testing)
- OWASP Top 10
- Python security patterns

**secret_detection** 🔒
- 100+ secret patterns
- AWS keys, tokens, private keys
- Prevents credential leaks

**gemnasium-python-dependency_scanning** 🔒
- CVE database
- Dependency vulnerabilities
- Upgrade recommendations

#### Custom Scanners

**security:credentials** ✅ MUST PASS
- Hardcoded secret detection
- Blocks on findings
- Uses ripgrep patterns

**security:pip-audit** ⚠️ CAN FAIL
- PyPA dependency auditor
- OSV database
- JSON reports

**security:bandit** ⚠️ CAN FAIL
- PyCQA security linter
- CWE mapping
- Code Quality reports

## Required Configuration (None!)

The pipeline works out of the box with zero configuration required.

### Optional CI/CD Variables

Configure in GitLab: **Settings > CI/CD > Variables**

| Variable | Default | Purpose |
|----------|---------|---------|
| `COVERAGE_MIN` | `80` | Minimum coverage threshold |
| `PYTEST_ARGS` | `-ra --strict-markers` | Additional pytest args |
| `SAST_EXCLUDED_PATHS` | `tests/,examples/` | Paths to exclude from SAST |

## Running Locally

### Prerequisites

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync --all-extras
```

### Quick Validation

```bash
# Run the validation script
./scripts/validate_pipeline.sh
```

### Individual Commands

```bash
# Testing
uv run pytest --cov=src/npm_mcp --cov-report=term-missing
uv run coverage report --fail-under=80

# Linting
uv tool install ruff
uv tool run ruff check .
uv tool run ruff format --check .

# Type checking
uv run mypy src/

# Security
pip install pip-audit bandit[toml]
pip-audit --format=markdown
bandit -r src/ -f screen
```

### Auto-Fix Issues

```bash
# Fix most linting issues
uv tool run ruff check --fix .

# Format all code
uv tool run ruff format .
```

## Viewing Results

### In GitLab UI

1. **Pipeline Overview**
   - Go to: **CI/CD > Pipelines**
   - Click on pipeline number
   - View job status and logs

2. **Coverage Report**
   - Visible in merge request widget
   - Or: **Analytics > Repository > Code coverage**

3. **Code Quality**
   - In merge request: **Code Quality** tab
   - Inline annotations in diff

4. **Security Findings**
   - **Security & Compliance > Vulnerability Report**
   - Filter by severity, scanner, status

5. **Test Reports**
   - In merge request: **Tests** tab
   - JUnit XML visualization

### Download Artifacts

1. Go to pipeline > job
2. Click **Browse** on right side
3. Download files:
   - `htmlcov/` - HTML coverage report
   - `coverage.xml` - Cobertura coverage
   - `ruff-lint.json` - Linting report
   - `mypy-report.xml` - Type checking report
   - `bandit-report.json` - Security report
   - `pip-audit-report.json` - Vulnerability report

## Troubleshooting

### Common Issues

#### 1. Pipeline Doesn't Trigger

**Problem**: No pipeline on commit/MR

**Solution**:
- Check CI/CD is enabled: **Settings > General > Visibility**
- Verify `.gitlab-ci.yml` syntax: **CI/CD > Editor > Validate**
- Check workflow rules match your scenario

#### 2. Tests Fail in CI, Pass Locally

**Problem**: Tests pass locally but fail in GitLab

**Solution**:
```bash
# Test with exact CI Python version
docker run -it --rm -v $(pwd):/app python:3.11-slim-bookworm bash
cd /app
pip install uv
uv sync --all-extras
uv run pytest
```

#### 3. Coverage Below Threshold

**Problem**: Coverage < 80%

**Solution**:
```bash
# View coverage report
uv run pytest --cov=src/npm_mcp --cov-report=html
open htmlcov/index.html

# Add tests for uncovered lines
# Or temporarily adjust threshold (not recommended)
```

#### 4. Linting Errors

**Problem**: Ruff reports violations

**Solution**:
```bash
# Auto-fix most issues
uv tool run ruff check --fix .

# Format code
uv tool run ruff format .

# Check what's left
uv tool run ruff check .
```

#### 5. Security Scanner False Positives

**Problem**: Bandit reports false positive

**Solution**:
```python
# Add inline comment
result = some_function()  # nosec B105

# Or configure in .bandit
```

#### 6. Slow Pipeline

**Problem**: Pipeline takes too long

**Solution**:
- Check cache is working (should be 30-60s with warm cache)
- Clear cache: **CI/CD > Pipelines > Clear Runner Caches**
- Ensure `uv.lock` is committed

### Getting Help

1. **Read documentation**: `docs/CI_CD_PIPELINE.md`
2. **Quick reference**: `docs/CI_CD_QUICK_REFERENCE.md`
3. **Check logs**: Click on failed job in GitLab
4. **Search GitLab docs**: https://docs.gitlab.com/ee/ci/
5. **Create issue**: Include pipeline URL and error message

## Performance

### Expected Times

| Scenario | Duration |
|----------|----------|
| Cold cache (first run) | 2-3 minutes |
| Warm cache (typical) | 30-60 seconds |
| Test stage only | 15-30 seconds |
| Lint stage only | 10-20 seconds |
| Security stage only | 30-60 seconds |

### Optimization Features

- **DAG Pipeline**: Parallel execution with `needs: []`
- **Smart Caching**: File-based cache keys
- **uv Package Manager**: 5-10x faster than pip
- **Slim Docker Images**: 130 MB base images
- **Pull-Only Caches**: Lint/security jobs read-only

## Maintenance

### Regular Tasks

**Weekly**:
- Review Security Dashboard
- Check for critical vulnerabilities

**Monthly**:
- Update dependencies: `uv lock --upgrade`
- Review coverage trends

**Quarterly**:
- Update security scanner rules
- Review pipeline performance
- Update Docker base images

**Annually**:
- Audit pipeline architecture
- Review tool versions
- Update documentation

### Updating Dependencies

```bash
# Update all dependencies
uv lock --upgrade

# Update specific package
uv pip install "package>=version"
uv lock

# Check for vulnerabilities
pip-audit

# Run tests
uv run pytest
```

## Success Criteria

### For Merge Requests

**Must Pass** (blocking):
- ✅ `test:py3.11` - All tests pass
- ✅ Coverage ≥ 80%
- ✅ `lint:ruff` - No linting violations
- ✅ `security:credentials` - No hardcoded secrets

**Informational** (non-blocking):
- ⚠️ `test:py3.12` - Python 3.12 compatibility
- ⚠️ `test:py3.13` - Python 3.13 compatibility
- ⚠️ `lint:mypy` - Type checking
- ⚠️ Security scanners - Low-severity findings

### For Production Releases

- All required jobs pass
- All security findings reviewed and addressed
- Coverage ≥ 80%
- No critical/high vulnerabilities
- Documentation updated
- Changelog updated

## Next Steps

1. **Commit and push** to trigger the pipeline
2. **Review the results** in GitLab UI
3. **Fix any issues** found
4. **Merge** when all checks pass

## Additional Resources

### Documentation
- [Complete Pipeline Documentation](docs/CI_CD_PIPELINE.md)
- [Quick Reference Guide](docs/CI_CD_QUICK_REFERENCE.md)
- [Pipeline Summary](docs/PIPELINE_SUMMARY.md)

### External Resources
- [GitLab CI/CD Documentation](https://docs.gitlab.com/ee/ci/)
- [uv Package Manager](https://docs.astral.sh/uv/)
- [Ruff Linter](https://docs.astral.sh/ruff/)
- [pytest Documentation](https://docs.pytest.org/)
- [GitLab Security Scanners](https://docs.gitlab.com/ee/user/application_security/)

### Tool Documentation
- [MyPy](https://mypy.readthedocs.io/)
- [Bandit](https://bandit.readthedocs.io/)
- [pip-audit](https://pypi.org/project/pip-audit/)

---

**Pipeline Version**: 2.0
**Last Updated**: 2025-11-01
**Status**: Production Ready
**Maintained By**: npm_mcp Team

## Questions?

- Check the [troubleshooting section](#troubleshooting)
- Read the [complete documentation](docs/CI_CD_PIPELINE.md)
- Create an issue with pipeline URL and error details
- Contact the maintainer team

**Happy coding! The pipeline is here to help, not hinder.**
