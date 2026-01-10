# CLAUDE.md - NPM MCP Server Contributor Guidelines

## Project Overview

**Project**: Nginx Proxy Manager MCP Server
**Package**: `npm-mcp`
**Repository**: https://github.com/wadew/npm-mcp
**Technology Stack**: Python 3.11+, MCP SDK, httpx, Pydantic 2.x

This project implements a comprehensive Model Context Protocol (MCP) server that enables Large Language Models to manage Nginx Proxy Manager (NPM) instances through natural language interactions.

### Features
- **28 Semantic Tools**: Complete NPM management via MCP
- **Multi-Instance Management**: Support for multiple NPM instances
- **Production-Ready Security**: JWT authentication, credential encryption
- **Full CRUD Operations**: Complete lifecycle management for all NPM resources
- **Bulk Operations**: Batch processing, export/import, filtering

---

## Development Guidelines

### Test-Driven Development (TDD)

**All contributions must follow TDD methodology:**

1. **RED Phase**: Write failing tests FIRST
   - Write test cases before ANY implementation code
   - Ensure tests fail for the right reasons
   - Cover edge cases, boundary conditions, and error scenarios
   - Include async test cases for async functions

2. **GREEN Phase**: Write minimal code to pass tests
   - Implement ONLY what's needed to pass tests
   - No premature optimization
   - No feature creep beyond current requirements
   - Keep implementation simple and clear

3. **REFACTOR Phase**: Improve code quality
   - Refactor for clarity and maintainability
   - Maintain 100% test pass rate during refactoring
   - Apply SOLID principles
   - Ensure type hints are complete and accurate

### Coverage Requirements
- Minimum **80% code coverage** for all modules
- **100% test pass rate** required before ANY commits
- Critical paths (authentication, API calls) must have high coverage
- All async functions must have async tests

### Testing Framework
- `pytest` for all tests
- `pytest-asyncio` for async tests
- `pytest-mock` for mocking external dependencies
- `httpx.MockTransport` for HTTP client mocking

---

## Code Quality Standards

### Every Python File Must Include
- Module-level docstring with purpose and usage
- Complete type hints for all functions and methods
- Comprehensive docstrings (Google style)
- Error handling with specific exceptions
- Logging using `structlog` at appropriate levels
- Associated test file with minimum 80% coverage

### Code Style
- Follow PEP 8 style guide
- Use `ruff` for linting and formatting
- Use `mypy` for static type checking
- Maximum line length: 100 characters
- Use meaningful variable names (no single letters except loop counters)

### Import Organization
```python
# Standard library imports
import asyncio
from typing import Optional

# Third-party imports
import httpx
from pydantic import BaseModel

# Local imports
from npm_mcp.auth.manager import AuthManager
from npm_mcp.models.proxy_host import ProxyHost
```

---

## Commit Standards

Use conventional commits format:
- `feat:` for new features
- `fix:` for bug fixes
- `docs:` for documentation
- `test:` for tests
- `refactor:` for refactoring
- `chore:` for maintenance

### Requirements
- One logical change per commit
- Include test updates with implementation changes
- Reference issue numbers when applicable

### Example Commit
```
feat: implement certificate renewal endpoint

- Add renewal logic to certificate tools
- Handle expired certificate edge cases
- Add tests for renewal scenarios

Refs: #42

Co-Authored-By: Claude <noreply@anthropic.com>
```

---

## Python Best Practices

### Async/Await
- Use `async/await` for all I/O operations (HTTP, file system)
- Use `asyncio.gather()` for concurrent operations
- Use `async with` for proper resource cleanup
- Handle `asyncio.CancelledError` appropriately

### Pydantic Models
- Use Pydantic v2 features
- Define validators for complex business logic
- Use `Field()` for metadata and constraints
- Create separate models for requests, responses, and internal data
- Use `model_config` for configuration

### Error Handling
- Create custom exception hierarchy in `npm_mcp.exceptions`
- Never use bare `except:` clauses
- Log errors with context before re-raising
- Use `tenacity` for retry logic on transient errors
- Validate all external inputs

### Logging
- Use `structlog` for structured logging
- Include context in all log messages (instance_name, etc.)
- Log levels:
  - DEBUG: Detailed diagnostic information
  - INFO: General informational messages
  - WARNING: Warning messages for degraded states
  - ERROR: Error messages for failures
  - CRITICAL: System-level failures
- **Never log credentials or sensitive data**

---

## Project Structure

```
npm_mcp/
├── .claude/                      # Claude Code guidelines
│   └── CLAUDE.md                 # This file
├── docs/                         # Documentation
│   ├── README.md                 # Documentation home
│   ├── TOOL_CATALOG.md           # All 28 tools documented
│   ├── INSTALLATION.md           # Installation guide
│   ├── CONFIGURATION.md          # Configuration guide
│   └── QUICKSTART.md             # Getting started guide
├── src/                          # Source code
│   └── npm_mcp/
│       ├── __init__.py
│       ├── __main__.py           # Entry point
│       ├── server.py             # MCP server
│       ├── config/               # Configuration management
│       ├── auth/                 # Authentication and token management
│       ├── client/               # NPM API client
│       ├── models/               # Pydantic models
│       ├── tools/                # MCP tools
│       └── utils/                # Utilities
├── tests/                        # Test suite
│   ├── unit/                     # Unit tests
│   ├── integration/              # Integration tests
│   └── conftest.py               # Pytest fixtures
├── examples/                     # Example scripts
├── pyproject.toml                # Project metadata
└── .gitignore                    # Git ignore rules
```

---

## Dependencies

### Core Dependencies
- Python >= 3.11
- mcp >= 1.19.0 (MCP SDK)
- httpx >= 0.28.0 (Async HTTP client)
- pydantic >= 2.12.0 (Data validation)
- pyyaml >= 6.0.3 (Config parsing)
- cryptography >= 46.0.0 (Encryption)
- keyring >= 25.6.0 (Credential storage)
- python-dotenv >= 1.1.0 (Environment variables)
- structlog >= 25.4.0 (Structured logging)
- tenacity >= 9.1.0 (Retry logic)

### Development Dependencies
- pytest >= 8.4.0
- pytest-asyncio >= 1.2.0
- pytest-cov >= 7.0.0
- pytest-mock >= 3.15.0
- ruff >= 0.14.0 (Linting and formatting)
- mypy >= 1.18.0 (Type checking)

---

## Git Workflow

### Branch Strategy
- `main`: Production-ready code
- `develop`: Integration branch for features
- `feature/*`: Feature branches
- `fix/*`: Bug fix branches

### Contribution Workflow
1. Fork the repository
2. Create a feature branch from `develop`
3. Write tests first (TDD)
4. Implement the feature
5. Ensure all tests pass locally
6. Run linters: `ruff check .` and `mypy src/`
7. Submit a pull request

### Quality Gates (Before Each Commit)
- [ ] All tests pass: `pytest`
- [ ] Coverage >= 80%: `pytest --cov`
- [ ] No linting errors: `ruff check .`
- [ ] No type errors: `mypy src/`
- [ ] Documentation updated if needed

---

## NPM API Reference

### Authentication Flow
1. POST to `/api/tokens` with credentials
2. Receive JWT token with configurable expiration
3. Include token in `Authorization: Bearer <token>` header
4. Handle 401 responses by re-authenticating

### API Base Paths
- Authentication: `/api/tokens`
- Nginx Resources: `/api/nginx/*`
- Users: `/api/users`
- Settings: `/api/settings`
- Reports: `/api/reports`

### Response Patterns
- Success: HTTP 200/201 with JSON body
- Validation Error: HTTP 400 with error details
- Authentication Error: HTTP 401
- Not Found: HTTP 404
- Server Error: HTTP 500

---

## References

- **Documentation**: See `docs/` directory
- **Tool Catalog**: `docs/TOOL_CATALOG.md` (All 28 MCP tools)
- **MCP Specification**: https://modelcontextprotocol.io/
- **Python SDK**: https://github.com/modelcontextprotocol/python-sdk

## Support

- **Issues**: https://github.com/wadew/npm-mcp/issues
- **Discussions**: https://github.com/wadew/npm-mcp/discussions

---

*This project follows Test-Driven Development principles. All contributions are welcome!*
