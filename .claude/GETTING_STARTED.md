# Getting Started with NPM MCP Server Development

## Quick Start

You're all set! The project has been fully initialized and is ready for Phase 1 implementation.

## What's Been Set Up

✅ **Project Structure**: Complete source and test directory structure
✅ **Configuration**: pyproject.toml with all dependencies and tools configured
✅ **Development Guidelines**: Comprehensive CLAUDE.md with TDD requirements
✅ **Phase Planning**: Detailed 2-week Phase 1 plan with 160+ tests mapped out
✅ **Session Management**: Structured logging for context preservation
✅ **Documentation**: Contributing guide and development workflow

## Next Steps

### 1. Set Up Development Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate     # On Windows

# Install dependencies
pip install -e ".[dev]"

# Verify installation
python -m npm_mcp
pytest --version
ruff --version
mypy --version
```

### 2. Review Key Documents

**Must Read** (in order):
1. `.claude/CLAUDE.md` - Complete development guidelines ⭐ **START HERE**
2. `.claude/phases/phase_1.md` - Your 2-week implementation roadmap
3. `CONTRIBUTING.md` - Development workflow and commands
4. `docs/PRD.md` - Product requirements (already reviewed)

### 3. Begin Phase 1 Implementation

Phase 1 is broken down into 14 days of work. You're currently at **Day 0 (Initialization) - Complete!**

**Day 1-2** (Next session):
- Set up virtual environment
- Install dependencies
- Verify all tools working
- Run initial (empty) test suite

**Day 3-4** (Following session):
- Begin Configuration System (TDD)
- Write tests for InstanceConfig
- Implement InstanceConfig Pydantic model
- Write tests for config loading
- Implement YAML config loader

See `.claude/phases/phase_1.md` for complete breakdown.

### 4. Follow TDD Methodology

**CRITICAL**: All code must follow strict TDD:

```bash
# 1. Write test (it should FAIL)
vim tests/unit/test_config/test_models.py
pytest tests/unit/test_config/test_models.py -v  # ❌ Should fail

# 2. Write minimal code to pass
vim src/npm_mcp/config/models.py
pytest tests/unit/test_config/test_models.py -v  # ✅ Should pass

# 3. Refactor if needed (keep tests green)
# 4. Commit
git add .
git commit -m "feat: implement InstanceConfig Pydantic model

- Add InstanceConfig with validation
- Add tests for all fields and edge cases
- Coverage: 95%"
```

## Project Organization

### Current Phase
- **Phase 1**: Foundation (Weeks 1-2)
- **Status**: Day 0 Complete, Ready for Day 1-2
- **Focus**: Config, Auth, HTTP Client, Data Models

### Session Tracking
- All sessions logged in `.claude/sessions/`
- Current: Session 1 (Initialization) - Complete
- Next: Session 2 (Phase 1, Day 1-2)

### Quality Standards
- **Test Coverage**: Minimum 80% (critical modules 85%+)
- **Linting**: `ruff check .` must pass
- **Type Checking**: `mypy src/` must pass
- **All Tests**: `pytest` must pass 100%

## Key Commands

```bash
# Run all tests
pytest

# Run tests with coverage
pytest --cov

# Run linter
ruff check .

# Fix linting issues automatically
ruff check --fix .

# Run type checker
mypy src/

# Run all quality checks
ruff check . && mypy src/ && pytest --cov

# Run the MCP server (when implemented)
python -m npm_mcp
```

## Architecture Overview

```
Phase 1 (Foundation):
┌─────────────────────┐
│  Configuration      │  ← Days 3-4
│  (YAML/Env/Encrypt) │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│  Authentication     │  ← Days 5-7
│  (JWT/Cache)        │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│  HTTP Client        │  ← Days 8-9
│  (httpx/Retry)      │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│  Data Models        │  ← Days 10-11
│  (Pydantic)         │
└─────────────────────┘
```

## Getting Help

- **TDD Confused?** Read `.claude/CLAUDE.md` section 1
- **Phase Unclear?** Check `.claude/phases/phase_1.md`
- **Tool Issues?** See `CONTRIBUTING.md`
- **Architecture Questions?** Review `docs/PRD.md` sections 6-7

## Ready to Code!

You're all set! The foundation is solid. Just follow the TDD methodology strictly, and you'll build a high-quality, well-tested MCP server.

**Next Command**:
```bash
# Set up your environment and start coding!
python -m venv venv && source venv/bin/activate && pip install -e ".[dev]"
```

Then proceed to Phase 1, Day 1-2 tasks in the next session.

---

**Project**: Nginx Proxy Manager MCP Server
**Status**: ✅ Initialized - Ready for Implementation
**Current Phase**: Phase 1 - Foundation
**Current Day**: Day 0 Complete → Day 1-2 Next
