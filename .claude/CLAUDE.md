# CLAUDE.md - NPM MCP Server Project Guidelines

## Project Context

**Project**: Nginx Proxy Manager MCP Server
**PRD Location**: `./docs/PRD.md`
**Current Phase**: Phase 5 - Release Preparation & Production Readiness (Weeks 9-10)
**Session**: 24 (Phase 5 Kickoff)
**Version**: 1.0.0-rc1 (Release Candidate)
**Technology Stack**: Python 3.11+, MCP SDK 1.19.0+, httpx 0.28+, Pydantic 2.12+

## Project Overview

This project implements a comprehensive Model Context Protocol (MCP) server that enables Large Language Models to manage Nginx Proxy Manager (NPM) instances through natural language interactions. The server provides:

- **28/28 Semantic Tools**: 100% PRD specification complete ✅
- **Multi-Instance Management**: Support for unlimited NPM instances
- **Production-Ready Security**: JWT authentication, credential encryption
- **Full CRUD Operations**: Complete lifecycle management for all NPM resources
- **Bulk Operations**: Advanced batch processing, export/import, filtering (5 operations)
- **85.72% Test Coverage**: 762 passing tests, production-ready quality

## Strict Adherence Rules

### 1. Test-Driven Development (TDD)

**CRITICAL**: Follow TDD methodology rigorously for ALL code:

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

**Coverage Requirements**:
- Minimum 80% code coverage for all modules
- 100% test pass rate required before ANY commits
- Critical paths (authentication, API calls) must have 100% coverage
- All async functions must have async tests

**Testing Framework**:
- Use `pytest` for all tests
- Use `pytest-asyncio` for async tests
- Use `pytest-mock` for mocking external dependencies
- Use `httpx.MockTransport` for HTTP client mocking

### 2. Session Management Protocol

**At Session Start**:
1. Read previous session summary from `.claude/sessions/session_[n].md`
2. Review current phase documentation in `.claude/phases/phase_[n].md`
3. Check test suite status with `pytest --collect-only`
4. Identify blocked items or dependencies from previous session
5. Load relevant context from `.claude/context/`

**During Session**:
1. Document ALL decisions in session log (`.claude/sessions/session_[n].md`)
2. Track completed tasks using TodoWrite tool
3. Note any deviations from the plan with rationale
4. Record questions and ambiguities for stakeholder clarification
5. Update metrics continuously (tests written, coverage, LOC)

**At Session End**:
1. Run full test suite: `pytest -v --cov=src/npm_mcp --cov-report=term-missing`
2. Ensure minimum 80% coverage maintained
3. Create session summary with:
   - Work completed
   - Tests written/passed
   - Code coverage metrics
   - Blockers encountered
   - Decisions made with rationale
   - Next session plan
4. Update phase progress in `.claude/phases/phase_[current].md`
5. Commit all changes with conventional commit messages
6. Push to GitLab if appropriate

### 3. Communication and Clarity Rules

**ALWAYS ASK when encountering**:
- Ambiguous requirements or unclear PRD sections
- Multiple valid implementation approaches with trade-offs
- Performance vs. maintainability decisions
- Security considerations or credential handling
- Third-party service integration questions
- NPM API behavior that's not documented
- Configuration format decisions

**Question Format**:
```markdown
## CLARIFICATION NEEDED

**Context**: [What you're working on]
**Ambiguity**: [What's unclear or has multiple interpretations]
**Options**:
  1. [Option 1 with pros/cons]
  2. [Option 2 with pros/cons]
  3. [Option 3 with pros/cons]

**Recommendation**: [Your suggested approach]
**Rationale**: [Why this is the best choice]
**Impact**: [How this affects other components/phases]
**Urgency**: [Blocking/High/Medium/Low]
```

### 4. Code Quality Standards

**Every Python file must include**:
- Module-level docstring with purpose and usage
- Complete type hints for all functions and methods
- Comprehensive docstrings (Google style)
- Error handling with specific exceptions
- Logging using `structlog` at appropriate levels
- Associated test file with minimum 80% coverage

**Code Style**:
- Follow PEP 8 style guide
- Use `ruff` for linting and formatting
- Use `mypy` for static type checking
- Maximum line length: 100 characters
- Use meaningful variable names (no single letters except loop counters)

**Import Organization**:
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

**Commit Standards**:
- Use conventional commits format:
  - `feat:` for new features
  - `fix:` for bug fixes
  - `docs:` for documentation
  - `test:` for tests
  - `refactor:` for refactoring
  - `chore:` for maintenance
- One logical change per commit
- Include test updates with implementation changes
- Reference issue/ticket numbers when applicable
- Sign-off commits with co-authorship for AI assistance

**Example Commit**:
```
feat: implement authentication manager with JWT token handling

- Add AuthManager class with token caching
- Implement automatic token refresh logic
- Add tests for token expiration scenarios
- Coverage: 95%

Refs: #12

Co-Authored-By: Claude <noreply@anthropic.com>
```

### 5. Python-Specific Best Practices

**Async/Await**:
- Use `async/await` for all I/O operations (HTTP, file system)
- Use `asyncio.gather()` for concurrent operations
- Use `async with` for proper resource cleanup
- Handle `asyncio.CancelledError` appropriately

**Pydantic Models**:
- Use Pydantic v2 features
- Define validators for complex business logic
- Use `Field()` for metadata and constraints
- Create separate models for requests, responses, and internal data
- Use `model_config` for configuration

**Error Handling**:
- Create custom exception hierarchy in `npm_mcp.exceptions`
- Never use bare `except:` clauses
- Log errors with context before re-raising
- Use `tenacity` for retry logic on transient errors
- Validate all external inputs

**Logging**:
- Use `structlog` for structured logging
- Include context in all log messages (instance_name, user_id, etc.)
- Log levels:
  - DEBUG: Detailed diagnostic information
  - INFO: General informational messages
  - WARNING: Warning messages for degraded states
  - ERROR: Error messages for failures
  - CRITICAL: System-level failures
- Never log credentials or sensitive data

## Available Agents

### Primary Agents

1. **Architect Agent** (`python-expert`)
   - **Role**: System design and architecture decisions
   - **Invoke for**: Major design decisions, pattern selection, module structure
   - **Context**: PRD, architecture documentation, current codebase
   - **Use when**: Designing new modules, making architectural choices

2. **Test Designer Agent** (`python-expert`)
   - **Role**: Test strategy and comprehensive test case design
   - **Invoke for**: Test planning, edge case identification, test data generation
   - **Context**: Requirements, implementation details, pytest patterns
   - **Use when**: Designing test suites, ensuring coverage

3. **Implementation Agent** (`python-expert`)
   - **Role**: Code implementation following TDD
   - **Invoke for**: Writing production code, implementing features
   - **Context**: Failing tests, design specifications, type hints
   - **Use when**: Implementing features after tests are written

4. **FastAPI Expert** (`fastapi-expert`)
   - **Role**: API design and implementation (if needed for admin interface)
   - **Invoke for**: REST API endpoints, request validation, response models
   - **Context**: API requirements, OpenAPI specs
   - **Use when**: Building HTTP endpoints or web interfaces

5. **Security Analyst** (`Security Expert`)
   - **Role**: Security reviews and vulnerability assessment
   - **Invoke for**: Credential handling, encryption, authentication flows
   - **Frequency**: Every authentication implementation, before each phase completion
   - **Use when**: Implementing security-critical features

### Specialist Sub-Agents

1. **AI Engineering Expert** (`ai-engineering-expert`)
   - **Role**: MCP protocol implementation, LLM integration
   - **Invoke for**: MCP tool design, protocol compliance, LLM optimization
   - **Frequency**: During tool implementation
   - **Use when**: Designing MCP tools, implementing server features

2. **GitLab CI/CD Expert** (`gitlab-cicd-expert`)
   - **Role**: CI/CD pipeline design and optimization
   - **Invoke for**: Pipeline creation, test automation, deployment
   - **Frequency**: Phase 5 (Release preparation)
   - **Use when**: Setting up automated testing and deployment

3. **Docker Expert** (`docker-expert`)
   - **Role**: Containerization and deployment
   - **Invoke for**: Dockerfile creation, multi-stage builds, optimization
   - **Frequency**: Phase 5 (Docker image creation)
   - **Use when**: Containerizing the application

## Multi-Agent Orchestration Patterns

### Pattern 1: TDD Development Cycle
```
User Request → Test Designer Agent (design tests) →
Implementation Agent (write code) →
Security Analyst (if security-related) →
Review → User
```

### Pattern 2: Architecture Decision
```
User Request → Architect Agent (design decision) →
Security Analyst (security review) →
Test Designer (test strategy) →
User approval → Implementation
```

### Pattern 3: Feature Implementation
```
Planning → Test Designer (write tests in parallel) ||
Implementation Agent (write code after tests) →
Review Agent (code review) →
Integration Tests → User
```

## Current Phase: Phase 5 - Release Preparation & Production Readiness

### Phase 5 Objectives
1. **CI/CD Pipeline**: Automated testing, linting, and deployment via GitLab CI/CD
2. **Docker Deployment**: Production-ready Docker image with multi-stage builds
3. **Documentation**: Comprehensive user documentation, API reference, examples
4. **Security Audit**: Review authentication, credential handling, dependencies
5. **Performance Benchmarks**: Document performance characteristics and limits
6. **Distribution**: PyPI package, Docker Hub image, installation guides
7. **Examples & Workflows**: Real-world usage examples and integration guides

### Phase 5 Progress (Session 24 - Starting)
- [ ] **Session 24**: CI/CD Pipeline & Docker (~2-3 hours)
- [ ] **Session 25**: Documentation Part 1 (Installation, Configuration, Usage) (~3-4 hours)
- [ ] **Session 26**: Examples & Benchmarks (~2-3 hours)
- [ ] **Session 27**: Security Audit & API Reference (~2-3 hours)
- [ ] **Session 28**: PyPI Package & Release (~1-2 hours)

### Phase 5 Success Criteria
- GitLab CI/CD pipeline operational (test, lint, build, deploy)
- Docker image published with < 200MB size
- Complete user documentation (installation, configuration, usage)
- Security audit passed (no critical vulnerabilities)
- Performance benchmarks documented (throughput, latency, resource usage)
- PyPI package published (version 1.0.0)
- 6+ example scripts demonstrating key workflows
- Release notes and changelog complete

### Phase 5 Implementation Checklist
See `.claude/phases/phase_5.md` for detailed checklist

## Previous Phases: All Complete ✅

### Phase 1 - Foundation ✅ COMPLETE
- ✅ Configuration system (YAML, env vars, encryption) - 96.05% coverage
- ✅ Authentication manager with JWT token caching - 82.93% coverage
- ✅ HTTP client with retry logic - 71.52% coverage
- ✅ NPM client with auth injection - 75.74% coverage
- ✅ All Pydantic models for NPM resources - 90%+ coverage
- ✅ InstanceManager for connection pooling - 93.25% coverage
- ✅ Structured logging with structlog - 96.49% coverage
- ✅ Overall coverage: 88.32% (exceeded 80% target)

See `.claude/phases/phase_1.md` for complete Phase 1 details

### Phase 2 - MCP Server & Core Tools ✅ COMPLETE
- ✅ FastMCP server with lifespan management
- ✅ Instance management tools (7 tools) - 89.96% coverage
- ✅ Proxy host tools (3 tools) - 83.46% coverage
- ✅ Certificate tools (3 tools) - 84.65% coverage
- ✅ Access list tools (2 tools) - 95.96% coverage
- ✅ 15 tools total, 85%+ overall coverage

See `.claude/phases/phase_2.md` for complete Phase 2 details

### Phase 3 - Extended Features ✅ COMPLETE
- ✅ Stream management tools (2 tools) - 79.21% coverage
- ✅ Redirection and dead host tools (4 tools) - 82.15% coverage
- ✅ User management tools (2 tools) - 84.66% coverage
- ✅ System and reporting tools (4 tools) - 88.46% coverage
- ✅ 12 tools total, 86.44% overall coverage
- ✅ 649 passing tests (98.0% pass rate)

See `.claude/phases/phase_3.md` for complete Phase 3 details
See `.claude/PHASE_3_COMPLETION.md` for comprehensive summary

### Phase 4 - Bulk Operations & Advanced Features ✅ COMPLETE
- ✅ Unified bulk operations tool (`npm_bulk_operations`) - 77.73% coverage
- ✅ Bulk operation models - 94.44% coverage
- ✅ Batch processing engine - 95.89% coverage
- ✅ 5 operations: renew_certificates, toggle_hosts, delete_resources, export_config, import_config
- ✅ Concurrent processing with configurable batch_size (1-50)
- ✅ Dry-run mode for all operations
- ✅ Advanced filtering (domain patterns, expiration windows)
- ✅ Configuration export/import (JSON and YAML formats)
- ✅ 65 bulk operation tests, 100% passing
- ✅ 28/28 tools (100% PRD specification) ✅
- ✅ 85.72% overall coverage

See `.claude/phases/phase_4.md` for complete Phase 4 details

## Project Structure

```
npm_mcp/
├── .claude/                      # Claude Code project management
│   ├── CLAUDE.md                 # This file
│   ├── agents/                   # Agent configurations
│   ├── sessions/                 # Session logs and summaries
│   ├── context/                  # Project context and knowledge
│   └── phases/                   # Phase documentation and progress
├── docs/                         # Documentation
│   ├── PRD.md                    # Product Requirements Document
│   ├── TOOL_CATALOG.md           # MCP tool specifications
│   ├── README.md                 # User documentation
│   └── RESEARCH_SUMMARY.md       # Research findings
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
├── pytest.ini                    # Pytest configuration
└── .gitignore                    # Git ignore rules
```

## Dependencies and Versions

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
- types-pyyaml >= 6.0.12.20250915 (Type stubs)

## Error Handling and Recovery

### On Test Failure
1. Analyze failure reason (implementation bug vs. test issue)
2. Review test output and stack trace
3. Fix root cause (not symptoms)
4. Re-run tests to verify fix
5. Document failure and resolution in session log

### On Ambiguity or Blocker
1. Document the ambiguity/blocker clearly
2. List possible interpretations or solutions
3. Choose safest default if low-risk, OR
4. Escalate to user for clarification with structured question format
5. Document decision and rationale in session log

### On Performance Issues
1. Profile to identify bottleneck using `cProfile` or `py-spy`
2. Document current metrics (response time, memory usage)
3. Propose optimization with trade-offs
4. Implement if within current phase scope
5. Add performance tests to prevent regression

### On Security Concerns
1. STOP implementation immediately
2. Invoke Security Analyst agent for review
3. Document security concern with potential impact
4. Escalate to user if critical
5. Implement recommended fixes
6. Add security tests

## Progress Tracking

### Metrics to Track
- Lines of code written (by module)
- Test coverage percentage (overall and per module)
- Number of tests written/passing/failing
- Documentation completeness (docstrings, README updates)
- Technical debt items identified
- Performance benchmarks (response time, memory)
- Security issues identified and resolved

### Daily Session Checklist

**Start of Session**:
- [ ] Load previous session summary
- [ ] Review current phase status and checklist
- [ ] Run test suite to verify clean state
- [ ] Update context with recent changes
- [ ] Identify session objectives (specific and measurable)

**During Session**:
- [ ] Follow TDD cycle strictly (RED-GREEN-REFACTOR)
- [ ] Document all decisions with rationale
- [ ] Ask for clarification when encountering ambiguity
- [ ] Maintain detailed session log
- [ ] Track metrics continuously (tests, coverage, LOC)
- [ ] Commit incrementally with descriptive messages

**End of Session**:
- [ ] Run full test suite: `pytest -v --cov`
- [ ] Verify coverage >= 80%
- [ ] Run linters: `ruff check .` and `mypy src/`
- [ ] Create detailed session summary
- [ ] Update phase progress tracker
- [ ] Plan next session objectives
- [ ] Commit all changes
- [ ] Update documentation if needed

## NPM API Specifics

### Authentication Flow
1. POST to `/api/tokens` with credentials
2. Receive JWT token with configurable expiration
3. Cache token in memory and optionally to disk (encrypted)
4. Include token in `Authorization: Bearer <token>` header
5. Handle 401 responses by re-authenticating
6. Refresh tokens proactively before expiration

### API Base Paths
- Authentication: `/api/tokens`
- Nginx Resources: `/api/nginx/*`
- Users: `/api/users`
- Settings: `/api/settings`
- Reports: `/api/reports`

### Common Response Patterns
- Success: HTTP 200/201 with JSON body
- Validation Error: HTTP 400 with error details
- Authentication Error: HTTP 401
- Not Found: HTTP 404
- Server Error: HTTP 500

### Instance Management
- Support multiple NPM instances simultaneously
- Each instance has separate connection pool and authentication
- Default instance used when not specified
- Instance context can be set for session-wide operations

## Git Workflow

### Branch Strategy
- `main`: Production-ready code
- `develop`: Integration branch for features
- `feature/*`: Feature branches
- `fix/*`: Bug fix branches
- `release/*`: Release preparation branches

### Commit Workflow
1. Ensure all tests pass locally
2. Run linters and type checkers
3. Stage changes: `git add <files>`
4. Commit with conventional message
5. Push to GitLab
6. Create merge request when feature is complete

### Merge Request Requirements
- All tests passing in CI
- Coverage >= 80%
- All linters passing (ruff, mypy)
- At least one approval
- No merge conflicts
- Documentation updated

## Quality Gates

### Before Each Commit
- [ ] All tests pass: `pytest`
- [ ] Coverage >= 80%: `pytest --cov`
- [ ] No linting errors: `ruff check .`
- [ ] No type errors: `mypy src/`
- [ ] Documentation updated

### Before Phase Completion
- [ ] All phase objectives met
- [ ] All deliverables complete
- [ ] Test coverage >= 80%
- [ ] Security review completed
- [ ] Performance benchmarks met
- [ ] Documentation complete
- [ ] Phase retrospective completed

### Before Release
- [ ] All phases complete
- [ ] Test coverage >= 80%
- [ ] Security audit passed
- [ ] Performance requirements met
- [ ] Documentation complete and published
- [ ] Examples working
- [ ] Docker image built and tested
- [ ] CI/CD pipeline functional

## References

- **PRD**: `./docs/PRD.md` (Complete product requirements)
- **Tool Catalog**: `./docs/TOOL_CATALOG.md` (All 28 MCP tools)
- **Research Summary**: `./docs/RESEARCH_SUMMARY.md` (API analysis)
- **NPM API**: NPM instance at `/api/schema` endpoint
- **MCP Specification**: https://modelcontextprotocol.io/
- **Python SDK**: https://github.com/modelcontextprotocol/python-sdk

## Contact and Support

- **Project Owner**: Wade Woolwine
- **GitLab**: https://gitlab.prod.thezephyrco.com/mcps/npm_mcp
- **Issues**: Use GitLab issues for bug reports and feature requests

---

**Last Updated**: 2025-01-28
**Document Version**: 1.1
**Current Phase**: Phase 5 - Release Preparation & Production Readiness
**Status**: 28/28 tools complete (100% PRD), 85.72% coverage, production-ready
