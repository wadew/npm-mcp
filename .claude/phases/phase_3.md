# Phase 3: Extended Features (Weeks 5-6)

## Overview

Phase 3 extends the MCP server with the remaining 12 tools across 4 categories: stream management, redirection/dead hosts, user management, and system/reporting. This phase completes nearly full NPM API coverage and brings the total tool count to 27 semantic tools.

**Status**: ✅ **COMPLETE**
**Start Date**: 2025-10-25 (Session 17)
**Completion Date**: 2025-10-27 (Session 20)
**Actual Duration**: 4 sessions (~9.5 hours)
**Dependencies**: Phase 2 COMPLETE (15 tools operational)
**Coverage**: 86.44% (exceeds 70% target)
**Tests**: 649 passing (98.0% pass rate)

## Prerequisites

- [x] Phase 2 complete (15 tools: instance, proxy, certificate, access list)
- [x] MCP server with FastMCP framework operational
- [x] InstanceManager handling multi-instance connections
- [x] Base tool patterns established
- [x] Test coverage >= 70% from Phase 2
- [ ] Phase 2 retrospective completed
- [ ] Phase 3 planning session with stakeholder approval

## Technical Specifications

### Architecture

Phase 3 builds on the established MCP server architecture from Phase 2:

```
┌─────────────────────────────────────────────────────────┐
│                    LLM Client                           │
│             (Claude Desktop, etc.)                      │
└─────────────────────┬───────────────────────────────────┘
                      │ MCP Protocol (JSON-RPC 2.0)
┌─────────────────────▼───────────────────────────────────┐
│                   MCP Server Layer                      │
│  ┌──────────────────────────────────────────────────┐   │
│  │  FastMCP Server (server.py)                      │   │
│  │  • 25 total tools (15 from Phase 2 + 10 new)    │   │
│  │  • Lifespan management                           │   │
│  │  • ServerContext injection                       │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Phase 3 Tool Implementations (tools/)           │   │
│  │  • Stream Management (2 tools)                   │   │
│  │  • Redirection & Dead Hosts (2 tools)           │   │
│  │  • User Management (2 tools)                     │   │
│  │  • System & Reporting (4 tools)                  │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Phase 2 Tools (Already Implemented)             │   │
│  │  • Instance Management (7 tools)                 │   │
│  │  • Proxy Hosts (3 tools)                         │   │
│  │  • Certificates (3 tools)                        │   │
│  │  • Access Lists (2 tools)                        │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────┐
│              Phase 1 Foundation Layer                   │
│  • InstanceManager (multi-instance support)             │
│  • NPMClient (HTTP client with auth)                    │
│  • AuthManager (JWT token management)                   │
│  • Pydantic Models (all NPM resources)                  │
└─────────────────────┬───────────────────────────────────┘
                      │ HTTP/REST
┌─────────────────────▼───────────────────────────────────┐
│              NPM Instance(s) API                         │
└─────────────────────────────────────────────────────────┘
```

### Components

#### 1. Stream Management Tools (`src/npm_mcp/tools/stream.py`)

**Purpose**: Manage TCP/UDP streams for port forwarding

**Tools**:
1. `npm_manage_stream` - Create, update, delete, enable, disable streams
2. `npm_list_streams` - List all streams with filtering

**Key Features**:
- TCP/UDP forwarding configuration
- Port management (1-65535)
- Optional SSL termination via certificates
- Enable/disable stream control
- Integration with certificate management

**NPM API Endpoints**:
- `GET /api/nginx/streams` - List streams
- `POST /api/nginx/streams` - Create stream
- `PUT /api/nginx/streams/{id}` - Update stream
- `DELETE /api/nginx/streams/{id}` - Delete stream
- `POST /api/nginx/streams/{id}/enable` - Enable stream
- `POST /api/nginx/streams/{id}/disable` - Disable stream

**Pydantic Model**: `Stream` (from Phase 1)

**Complexity**: Medium (simpler than proxy hosts, similar patterns)

---

#### 2. Redirection & Dead Host Tools (`src/npm_mcp/tools/redirection.py`)

**Purpose**: Manage URL redirections and 404/dead hosts

**Tools**:
3. `npm_manage_redirection` - Create, update, delete URL redirections
4. `npm_manage_dead_host` - Create, update, delete dead hosts

**Key Features**:
- HTTP redirection management (301, 302, 307, 308)
- Scheme preservation or override
- Path preservation option
- Dead host configuration for catch-all domains
- SSL certificate integration

**NPM API Endpoints**:
- `GET /api/nginx/redirection-hosts` - List redirections
- `POST /api/nginx/redirection-hosts` - Create redirection
- `PUT /api/nginx/redirection-hosts/{id}` - Update redirection
- `DELETE /api/nginx/redirection-hosts/{id}` - Delete redirection
- `GET /api/nginx/dead-hosts` - List dead hosts
- `POST /api/nginx/dead-hosts` - Create dead host
- `PUT /api/nginx/dead-hosts/{id}` - Update dead host
- `DELETE /api/nginx/dead-hosts/{id}` - Delete dead host

**Pydantic Models**: `RedirectionHost`, `DeadHost` (from Phase 1)

**Complexity**: Low (simpler than proxy hosts)

---

#### 3. User Management Tools (`src/npm_mcp/tools/user.py`)

**Purpose**: Manage NPM users and permissions

**Tools**:
5. `npm_manage_user` - Create, update, delete users, change passwords
6. `npm_list_users` - List all users

**Key Features**:
- User CRUD operations
- Password management (creation, change)
- Permission management (admin, granular permissions)
- Email validation
- User status tracking

**NPM API Endpoints**:
- `GET /api/users` - List users
- `POST /api/users` - Create user
- `GET /api/users/{id}` - Get user
- `PUT /api/users/{id}` - Update user
- `DELETE /api/users/{id}` - Delete user
- `PUT /api/users/{id}/password` - Change password
- `PUT /api/users/{id}/permissions` - Update permissions

**Pydantic Model**: `User` (from Phase 1)

**Complexity**: Medium (password handling, permission validation)

**Security Considerations**:
- Never log passwords in plain text
- Mask passwords in responses
- Validate password complexity
- Require current password for password changes
- Admin permission required for user management

---

#### 4. System & Reporting Tools (`src/npm_mcp/tools/system.py`)

**Purpose**: System configuration and operational reporting

**Tools**:
7. `npm_get_system_settings` - Get current system settings
8. `npm_update_system_settings` - Update system settings
9. `npm_get_audit_logs` - Retrieve audit logs with filtering
10. `npm_get_host_reports` - Get performance reports for hosts

**Key Features**:
- System configuration management
- Let's Encrypt email configuration
- Default site configuration
- Audit log retrieval with filtering (date, user, action)
- Host performance metrics (requests, bandwidth, response time)
- Time-range filtering (1h, 24h, 7d, 30d)

**NPM API Endpoints**:
- `GET /api/settings` - Get settings
- `PUT /api/settings` - Update settings
- `GET /api/audit-log` - Get audit logs
- `GET /api/reports/hosts` - Get host reports

**Pydantic Models**: `Settings`, `AuditLog` (from Phase 1)

**Complexity**:
- Settings: Low (simple key-value updates)
- Audit logs: Medium (filtering, pagination)
- Reports: Medium (time-range handling, metrics aggregation)

---

### Integration with Phase 1 & Phase 2

**Reuse Existing Patterns**:
- Use `BaseTool` helpers (from Phase 2)
- Use `InstanceManager.get_client()` for NPM access
- Use Phase 1 Pydantic models for validation
- Use Phase 1 NPMClient for HTTP communication
- Follow Phase 2 tool implementation patterns

**Tool Implementation Template** (from Phase 2):
```python
from mcp.server.fastmcp import Context
from typing import Literal, Optional, List, Dict, Any
from npm_mcp.tools.base import BaseTool

@mcp.tool()
async def npm_manage_stream(
    operation: Literal["create", "update", "delete", "enable", "disable"],
    ctx: Context,
    instance_name: Optional[str] = None,
    stream_id: Optional[int] = None,
    incoming_port: Optional[int] = None,
    forwarding_host: Optional[str] = None,
    forwarding_port: Optional[int] = None,
    tcp_forwarding: Optional[bool] = None,
    udp_forwarding: Optional[bool] = None,
    # ... additional parameters
) -> Dict[str, Any]:
    """
    Create, update, delete, enable, or disable TCP/UDP streams.

    Args:
        operation: Operation to perform
        ctx: MCP context (auto-injected)
        instance_name: Target instance (optional, uses active instance)
        stream_id: Stream ID (required for update/delete/enable/disable)
        incoming_port: Port to listen on (1-65535)
        forwarding_host: Target host IP/hostname
        forwarding_port: Target port (1-65535)
        tcp_forwarding: Enable TCP forwarding
        udp_forwarding: Enable UDP forwarding

    Returns:
        Operation result with stream details
    """
    # Get server context
    server_ctx = BaseTool.get_server_context(ctx)

    # Log operation
    BaseTool.log_operation(
        ctx,
        operation=f"stream_{operation}",
        instance_name=instance_name or "active"
    )

    try:
        # Get NPM client
        client = await BaseTool.get_instance_client(ctx, instance_name)

        # Validate and execute operation
        if operation == "create":
            # Validate required parameters
            # Build request body
            # Call NPM API
            # Parse response with Pydantic model
            pass

        # ... handle other operations

    except Exception as e:
        return BaseTool.handle_error(ctx, e, f"stream_{operation}")
```

## Implementation Checklist

### Week 1: Stream, Redirection, Dead Host, User Tools (Sessions 16-18)

#### Session 16: Stream Management Tools (2 tools)

**Objective**: Implement stream management for TCP/UDP forwarding

- [ ] **TDD**: Write tests for npm_manage_stream (create operation)
- [ ] Implement npm_manage_stream create logic
- [ ] **TDD**: Write tests for npm_manage_stream (update/delete)
- [ ] Implement npm_manage_stream update/delete logic
- [ ] **TDD**: Write tests for npm_manage_stream (enable/disable)
- [ ] Implement npm_manage_stream enable/disable logic
- [ ] **TDD**: Write tests for npm_list_streams with filtering
- [ ] Implement npm_list_streams
- [ ] **TDD**: Write tests for TCP/UDP configuration validation
- [ ] Implement port validation (1-65535)
- [ ] **TDD**: Write tests for SSL certificate integration
- [ ] Implement certificate_id support for SSL termination
- [ ] Register 2 tools with FastMCP server
- [ ] Test stream tools with mock NPM API

**Tests**: 25-30 test cases
**Coverage Target**: > 80% for stream module
**Deliverables**: 2 functional stream management tools

---

#### Session 17: Redirection & Dead Host Tools (2 tools)

**Objective**: Implement URL redirection and dead host management

- [ ] **TDD**: Write tests for npm_manage_redirection (create)
- [ ] Implement npm_manage_redirection create logic
- [ ] **TDD**: Write tests for npm_manage_redirection (update/delete)
- [ ] Implement npm_manage_redirection update/delete logic
- [ ] **TDD**: Write tests for HTTP status code validation
- [ ] Implement status code validation (301, 302, 307, 308)
- [ ] **TDD**: Write tests for scheme and path preservation
- [ ] Implement forward_scheme and preserve_path logic
- [ ] **TDD**: Write tests for npm_manage_dead_host (create)
- [ ] Implement npm_manage_dead_host create logic
- [ ] **TDD**: Write tests for npm_manage_dead_host (update/delete)
- [ ] Implement npm_manage_dead_host update/delete logic
- [ ] **TDD**: Write tests for certificate integration
- [ ] Implement SSL certificate support
- [ ] Register 2 tools with FastMCP server
- [ ] Test redirection and dead host tools

**Tests**: 20-25 test cases
**Coverage Target**: > 80% for redirection module
**Deliverables**: 2 functional redirection/dead host tools

---

#### Session 18: User Management Tools (2 tools)

**Objective**: Implement user and permission management

- [ ] **TDD**: Write tests for npm_manage_user (create)
- [ ] Implement npm_manage_user create logic with password handling
- [ ] **TDD**: Write tests for npm_manage_user (update/delete)
- [ ] Implement npm_manage_user update/delete logic
- [ ] **TDD**: Write tests for npm_manage_user (change_password)
- [ ] Implement password change with current password verification
- [ ] **TDD**: Write tests for permission management
- [ ] Implement granular permission handling
- [ ] **TDD**: Write tests for password masking in responses
- [ ] Implement password masking for security
- [ ] **TDD**: Write tests for email validation
- [ ] Implement email format validation
- [ ] **TDD**: Write tests for admin permission checks
- [ ] Implement admin-only operations
- [ ] **TDD**: Write tests for npm_list_users
- [ ] Implement npm_list_users
- [ ] **Security Review**: Review password handling with Security Analyst
- [ ] Register 2 tools with FastMCP server
- [ ] Test user management tools

**Tests**: 30-35 test cases
**Coverage Target**: > 80% for user module
**Deliverables**: 2 functional user management tools

**Security Requirements**:
- Password complexity validation
- Password masking in all responses
- Current password verification for password changes
- Admin permission enforcement
- No password logging

---

### Week 2: System/Reporting Tools & Integration Testing (Sessions 19-20)

#### Session 19: System & Reporting Tools (4 tools)

**Objective**: Implement system configuration and reporting

- [ ] **TDD**: Write tests for npm_get_system_settings
- [ ] Implement npm_get_system_settings
- [ ] **TDD**: Write tests for npm_update_system_settings
- [ ] Implement npm_update_system_settings
- [ ] **TDD**: Write tests for settings validation
- [ ] Implement settings validation (valid keys, value types)
- [ ] **TDD**: Write tests for npm_get_audit_logs (no filters)
- [ ] Implement npm_get_audit_logs basic listing
- [ ] **TDD**: Write tests for npm_get_audit_logs (with filters)
- [ ] Implement date range, user, and action filtering
- [ ] **TDD**: Write tests for pagination in audit logs
- [ ] Implement pagination (page, limit)
- [ ] **TDD**: Write tests for npm_get_host_reports (basic)
- [ ] Implement npm_get_host_reports with time range
- [ ] **TDD**: Write tests for npm_get_host_reports (filtering)
- [ ] Implement host_ids filter and metrics selection
- [ ] **TDD**: Write tests for time range validation
- [ ] Implement time range validation (1h, 24h, 7d, 30d)
- [ ] Register 4 tools with FastMCP server
- [ ] Test system and reporting tools

**Tests**: 35-40 test cases
**Coverage Target**: > 80% for system module
**Deliverables**: 4 functional system/reporting tools

---

#### Session 20: Phase 3 Integration Testing & Completion

**Objective**: Comprehensive testing and Phase 3 wrap-up

- [ ] **Integration Tests**: Write end-to-end stream workflow tests
- [ ] Test: Create stream → Enable → Disable → Delete
- [ ] **Integration Tests**: Write redirection workflow tests
- [ ] Test: Create redirection with SSL → Update → Delete
- [ ] **Integration Tests**: Write user management workflow tests
- [ ] Test: Create user → Update permissions → Change password → Delete
- [ ] **Integration Tests**: Write system/reporting workflow tests
- [ ] Test: Update settings → Get audit logs → Get host reports
- [ ] **Integration Tests**: Cross-category integration tests
- [ ] Test: Create user → User creates proxy host → Audit logs show action
- [ ] Test: Create certificate → Use in redirection → Reports show usage
- [ ] Run full Phase 3 test suite
- [ ] Verify all 10 new tools passing tests
- [ ] Run full project test suite (Phase 1 + 2 + 3)
- [ ] Verify no regression in existing tools (15 from Phase 2)
- [ ] Verify overall coverage >= 70%
- [ ] Verify critical modules >= 80% coverage
- [ ] Run linters (`ruff check .`)
- [ ] Run type checkers (`mypy src/`)
- [ ] Create Phase 3 completion summary
- [ ] Update phase_3.md with completion status
- [ ] Create Phase 3 retrospective document
- [ ] Plan Phase 4 kickoff

**Tests**: 25-30 integration tests
**Deliverables**:
- Complete Phase 3 with 10 functional tools
- Total 25 tools (7 instance + 3 proxy + 3 cert + 2 access + 2 stream + 2 redirection + 2 user + 4 system)
- Integration test suite
- Phase 3 retrospective

---

## Testing Requirements

### Unit Tests

**Coverage**: > 70% for all Phase 3 modules, > 80% for critical modules

**Test Categories**:

1. **Stream Tools Tests** (`tests/unit/test_tools/test_stream.py`) - 30 tests
   - npm_manage_stream: create, update, delete, enable, disable
   - Port validation (1-65535)
   - TCP/UDP configuration validation
   - Certificate ID integration
   - npm_list_streams: basic, with filters (enabled_only, protocol)
   - Error handling (invalid port, missing parameters)

2. **Redirection Tools Tests** (`tests/unit/test_tools/test_redirection.py`) - 25 tests
   - npm_manage_redirection: create, update, delete
   - HTTP status code validation (301, 302, 307, 308)
   - Scheme validation (http, https, $scheme)
   - Path preservation logic
   - Certificate integration
   - npm_manage_dead_host: create, update, delete
   - Domain name validation
   - Error handling

3. **User Tools Tests** (`tests/unit/test_tools/test_user.py`) - 35 tests
   - npm_manage_user: create, update, delete, change_password
   - Password masking in responses
   - Email validation
   - Permission validation (admin, granular)
   - Current password verification for password changes
   - Admin permission enforcement
   - npm_list_users: basic listing
   - Error handling (weak password, invalid email, permission denied)

4. **System Tools Tests** (`tests/unit/test_tools/test_system.py`) - 40 tests
   - npm_get_system_settings: basic retrieval
   - npm_update_system_settings: update, validation
   - Settings key validation
   - npm_get_audit_logs: basic, with date range, with user filter, with action filter
   - Pagination (page, limit)
   - npm_get_host_reports: basic, with time range, with host_ids, with metrics
   - Time range validation (1h, 24h, 7d, 30d)
   - Error handling (invalid date format, invalid time range)

**Total Phase 3 Unit Tests**: ~130 tests

### Integration Tests

1. **Stream Integration** (`tests/integration/test_stream_integration.py`) - 5 tests
   - Create stream with SSL → Verify configuration
   - Enable/disable stream lifecycle
   - Update stream configuration → Verify changes
   - Delete stream → Verify cleanup
   - List streams with filters

2. **Redirection Integration** (`tests/integration/test_redirection_integration.py`) - 5 tests
   - Create redirection with SSL certificate → Test redirect
   - Create dead host → Verify 404 handling
   - Update redirection scheme → Verify changes
   - Delete redirection → Verify cleanup

3. **User Integration** (`tests/integration/test_user_integration.py`) - 6 tests
   - Create user with permissions → Authenticate as user
   - Update user permissions → Verify permission changes
   - Change user password → Authenticate with new password
   - Admin creates user → Non-admin tries to create user (should fail)
   - Delete user → Verify user removed

4. **System Integration** (`tests/integration/test_system_integration.py`) - 6 tests
   - Update system settings → Verify settings applied
   - Create resources → Get audit logs → Verify logged actions
   - Create proxy hosts → Get host reports → Verify metrics
   - Filter audit logs by user → Verify correct filtering
   - Filter audit logs by date range → Verify correct filtering

5. **Cross-Category Integration** (`tests/integration/test_cross_category.py`) - 8 tests
   - Create user → User creates proxy host → Audit logs show creation
   - Create certificate → Use in stream → Verify SSL termination
   - Create certificate → Use in redirection → Verify SSL redirect
   - Create access list → Apply to proxy host → Get audit logs
   - Multi-instance: Create stream on instance A and instance B
   - Bulk operations: Create multiple streams, redirections, users
   - Export configuration → Verify all Phase 3 resources included
   - Import configuration → Verify Phase 3 resources created

**Total Phase 3 Integration Tests**: ~30 tests

### Mocking Strategy

- **NPM API Responses**: Use `httpx.MockTransport` for HTTP mocking
- **ServerContext**: Reuse Phase 2 fixtures
- **Instance Manager**: Mock for tool isolation, test real for integration
- **Authentication**: Mock JWT tokens for unit tests
- **Date/Time**: Mock for audit log and report time filtering tests

### Test Fixtures

```python
# tests/conftest.py (additions)

@pytest.fixture
def mock_stream_data():
    """Sample stream data for testing"""
    return {
        "id": 10,
        "incoming_port": 3306,
        "forwarding_host": "192.168.1.50",
        "forwarding_port": 3306,
        "tcp_forwarding": True,
        "udp_forwarding": False,
        "enabled": True,
        "created_on": "2025-10-26T10:00:00Z"
    }

@pytest.fixture
def mock_redirection_data():
    """Sample redirection data for testing"""
    return {
        "id": 8,
        "domain_names": ["old.example.com"],
        "forward_scheme": "https",
        "forward_domain_name": "new.example.com",
        "forward_http_code": 301,
        "preserve_path": True,
        "created_on": "2025-10-26T10:00:00Z"
    }

@pytest.fixture
def mock_user_data():
    """Sample user data for testing"""
    return {
        "id": 5,
        "name": "John Doe",
        "email": "john@example.com",
        "is_admin": False,
        "permissions": {
            "visibility": "user",
            "proxy_hosts": "manage"
        },
        "created_on": "2025-10-26T10:00:00Z"
    }

@pytest.fixture
def mock_audit_log_data():
    """Sample audit log data for testing"""
    return [
        {
            "id": 1523,
            "created_on": "2025-10-26T10:30:00Z",
            "user_id": 1,
            "user_email": "admin@example.com",
            "action": "created",
            "object_type": "proxy-host",
            "object_id": 42,
            "meta": {"domain_names": ["api.example.com"]}
        }
    ]
```

## Success Criteria

### Functional Requirements
- [ ] All 10 Phase 3 tools registered and functional
- [ ] Stream management working (create, update, delete, enable, disable)
- [ ] Redirection and dead host management working
- [ ] User management working with secure password handling
- [ ] System settings and reporting working
- [ ] All tools integrate with InstanceManager for multi-instance support
- [ ] Error handling returns MCP-compliant error responses
- [ ] Pydantic models used for structured outputs

### Testing Requirements
- [ ] All unit tests passing (~130 Phase 3 tests)
- [ ] All integration tests passing (~30 Phase 3 tests)
- [ ] Test coverage >= 70% overall (Phase 1 + 2 + 3)
- [ ] Phase 3 modules >= 80% coverage
- [ ] No regression in Phase 1 or Phase 2 tests
- [ ] Security tests passing for user/password management

### Quality Requirements
- [ ] All linters passing (`ruff check .`)
- [ ] All type checks passing (`mypy src/`)
- [ ] All docstrings complete (Google style)
- [ ] Logging integrated (operations, errors, security events)
- [ ] No security vulnerabilities (password handling, audit logging)
- [ ] Code review completed

### Documentation Requirements
- [ ] All 10 tools documented with examples
- [ ] Tool Catalog updated with Phase 3 tools
- [ ] Security best practices documented for user management
- [ ] Audit log filtering guide
- [ ] Host reports interpretation guide

### Performance Requirements
- [ ] Tool execution < 2 seconds (for simple operations)
- [ ] Audit log retrieval < 3 seconds (for 1000 entries)
- [ ] Report generation < 5 seconds (for 24h range)
- [ ] No memory leaks in long-running server

## Deliverables

### 1. Code

**New Modules**:
- `src/npm_mcp/tools/stream.py` - 2 stream management tools (~400 lines)
- `src/npm_mcp/tools/redirection.py` - 2 redirection/dead host tools (~350 lines)
- `src/npm_mcp/tools/user.py` - 2 user management tools (~450 lines)
- `src/npm_mcp/tools/system.py` - 4 system/reporting tools (~600 lines)

**Total**: ~1800 lines of production code

### 2. Tests

**Test Files**:
- `tests/unit/test_tools/test_stream.py` - Stream tool tests (~600 lines)
- `tests/unit/test_tools/test_redirection.py` - Redirection tool tests (~500 lines)
- `tests/unit/test_tools/test_user.py` - User tool tests (~700 lines)
- `tests/unit/test_tools/test_system.py` - System tool tests (~800 lines)
- `tests/integration/test_stream_integration.py` - Stream integration (~300 lines)
- `tests/integration/test_redirection_integration.py` - Redirection integration (~300 lines)
- `tests/integration/test_user_integration.py` - User integration (~400 lines)
- `tests/integration/test_system_integration.py` - System integration (~400 lines)
- `tests/integration/test_cross_category.py` - Cross-category integration (~500 lines)

**Total**: ~4500 lines of test code, ~160 tests

### 3. Documentation

- Updated `README.md` with Phase 3 features
- Tool usage examples for all 10 new tools
- User management security guide
- Audit log filtering and analysis guide
- Host reports interpretation guide
- Phase 3 retrospective document

### 4. Configuration

- Example configurations for streams, redirections, users
- Security best practices for user management
- Audit log retention policies (documentation)

## Blockers and Risks

### Identified Blockers
None yet (will be updated during implementation)

### Potential Risks

1. **Password Handling Security**
   - **Impact**: High (security vulnerability)
   - **Probability**: Medium
   - **Mitigation**: Security review, password masking, no logging, use bcrypt/similar

2. **Audit Log Performance**
   - **Impact**: Medium (slow response times for large datasets)
   - **Probability**: Medium
   - **Mitigation**: Pagination, efficient filtering, consider caching for reports

3. **Permission Model Complexity**
   - **Impact**: Medium (incorrect permission enforcement)
   - **Probability**: Low
   - **Mitigation**: Clear permission model documentation, comprehensive tests

4. **Report Data Format Changes**
   - **Impact**: Low (NPM API may change report format)
   - **Probability**: Low
   - **Mitigation**: Flexible parsing, version detection, graceful degradation

5. **Multi-Instance State for System Settings**
   - **Impact**: Low (settings updates to wrong instance)
   - **Probability**: Low
   - **Mitigation**: Clear instance selection, confirmation messages

## Architecture Decisions

### Decision 1: User Password Handling

**Context**: How to handle user passwords securely

**Options**:
1. **Hash Passwords Client-Side**: Hash before sending to NPM
2. **Pass-Through**: Send passwords directly to NPM API
3. **Never Store/Log**: Mask immediately after validation

**Chosen**: Pass-Through + Never Store/Log

**Rationale**:
- NPM API handles password hashing (bcrypt)
- MCP server acts as proxy, doesn't need to hash
- Critical: Never log passwords, always mask in responses
- Validate password complexity before sending

**Trade-offs**:
- Passwords transmitted in plaintext over HTTPS (acceptable)
- Cannot enforce MCP-level password policies (rely on NPM)

**Security Measures**:
- Always use HTTPS for NPM communication
- Mask passwords in all responses
- Never log passwords (even in debug mode)
- Validate current password before allowing password changes
- Require admin permissions for user management

---

### Decision 2: Audit Log Storage

**Context**: Should MCP server cache audit logs or always fetch from NPM?

**Options**:
1. **Always Fetch**: Query NPM API every time
2. **Cache with TTL**: Cache logs for N seconds
3. **Local Storage**: Store logs locally for faster queries

**Chosen**: Always Fetch (Option 1)

**Rationale**:
- Audit logs must be accurate and up-to-date
- Caching risks showing stale data
- NPM is source of truth for audit trail
- Pagination handles large datasets efficiently

**Trade-offs**:
- Slower queries for large datasets (acceptable for admin operations)
- More API calls to NPM (acceptable with rate limiting)

**Future Enhancement**: Consider caching for read-heavy scenarios in Phase 4

---

### Decision 3: Report Time Range Format

**Context**: How to specify time ranges for host reports

**Options**:
1. **Predefined Ranges**: "1h", "24h", "7d", "30d"
2. **Absolute Dates**: ISO 8601 timestamps
3. **Both**: Support both formats

**Chosen**: Predefined Ranges (Option 1)

**Rationale**:
- Matches NPM API format
- Simpler for LLMs to use
- Covers most common use cases
- Easier validation

**Trade-offs**:
- Less flexible (cannot specify arbitrary date ranges)
- Good enough for Phase 3

**Future Enhancement**: Add custom date ranges in Phase 4 if needed

---

### Decision 4: Stream vs. Proxy Host Complexity

**Context**: Should streams have location-based routing like proxy hosts?

**Answer**: No

**Rationale**:
- NPM API doesn't support locations for streams
- Streams are simpler: port-to-port forwarding
- Keep tool complexity aligned with API capabilities

---

## Tool Prioritization Strategy

### Implementation Order (Sessions 16-20)

**Session 16**: Stream Management (2 tools)
- Priority: High (TCP/UDP forwarding is common use case)
- Complexity: Medium (simpler than proxy hosts)
- Dependencies: Certificate management (SSL termination)
- Order:
  1. npm_list_streams - Simpler, establishes pattern
  2. npm_manage_stream - More complex, all operations

**Session 17**: Redirection & Dead Hosts (2 tools)
- Priority: Medium (less common than streams)
- Complexity: Low (simplest Phase 3 tools)
- Dependencies: Certificate management
- Order:
  1. npm_manage_redirection - Main feature
  2. npm_manage_dead_host - Simpler variant

**Session 18**: User Management (2 tools)
- Priority: High (essential for multi-user deployments)
- Complexity: Medium (password security critical)
- Dependencies: None
- Order:
  1. npm_list_users - Simpler, establishes pattern
  2. npm_manage_user - Complex, requires security review

**Session 19**: System & Reporting (4 tools)
- Priority: Medium-High (admin/monitoring features)
- Complexity: Medium (filtering, pagination)
- Dependencies: Completed Phase 3 tools (for audit logs to have data)
- Order:
  1. npm_get_system_settings - Simplest
  2. npm_update_system_settings - Simple update
  3. npm_get_audit_logs - Medium (filtering)
  4. npm_get_host_reports - Medium (time ranges)

**Session 20**: Integration Testing
- Priority: Critical (validation)
- Complexity: Medium
- Dependencies: All 10 Phase 3 tools complete

### Rationale

- **Streams first**: Common use case, establishes Phase 3 patterns
- **Redirections second**: Quick wins, low complexity
- **Users third**: Critical for security, needs dedicated session
- **System/reporting fourth**: Builds on all other tools for audit logs
- **Integration last**: Validates everything works together

---

## Next Steps After Phase 3

Once Phase 3 is complete:

1. **Review Phase 3 Retrospective**
   - Evaluate what worked well
   - Identify improvements for Phase 4
   - Document lessons learned

2. **Update Documentation**
   - Update `.claude/CLAUDE.md` with current phase = Phase 4
   - Create Phase 4 documentation (`.claude/phases/phase_4.md`)
   - Update Tool Catalog with all 25 tools

3. **Phase 4 Planning** (Bulk Operations)
   - `npm_bulk_update_certificates` - Renew/delete multiple certificates
   - `npm_bulk_toggle_hosts` - Enable/disable multiple proxy hosts
   - `npm_export_configuration` - Full configuration backup
   - `npm_import_configuration` - Configuration restore
   - `npm_sync_configuration` - Cross-instance sync
   - **Total Phase 4**: 3-5 tools (some may be combined)

4. **Continue TDD Methodology**
   - Maintain 70%+ overall coverage
   - 80%+ for critical modules
   - All tests passing before commits
   - Regular integration testing

5. **Performance Testing**
   - Benchmark bulk operations
   - Test with large datasets (1000+ proxy hosts)
   - Memory profiling for long-running server

6. **Security Audit**
   - Review password handling
   - Review credential storage
   - Review audit logging completeness
   - External security scan (if required)

---

## References

### Documentation
- **PRD Section 10.3**: Phase 3 Technical Implementation (lines 1177-1187)
- **PRD Section 7**: Tool Catalog (28 tools)
- **Tool Catalog**: `docs/TOOL_CATALOG.md` - Complete tool specifications
  - Section 5: Stream Management (lines 800-904)
  - Section 6: Redirection & Dead Hosts (lines 906-996)
  - Section 7: User Management (lines 998-1098)
  - Section 8: System & Reporting (lines 1100-1245)
- **Phase 2 Summary**: `.claude/phases/phase_2.md` - Phase 2 patterns and architecture
- **Phase 1 Summary**: `.claude/phases/phase_1.md` - Foundation components

### NPM API Endpoints
- **Streams**: `/api/nginx/streams`
- **Redirections**: `/api/nginx/redirection-hosts`
- **Dead Hosts**: `/api/nginx/dead-hosts`
- **Users**: `/api/users`
- **Settings**: `/api/settings`
- **Audit Logs**: `/api/audit-log`
- **Reports**: `/api/reports/hosts`

### MCP Resources
- **MCP Specification**: https://modelcontextprotocol.io/specification/2025-06-18
- **MCP Python SDK**: https://github.com/modelcontextprotocol/python-sdk
- **FastMCP Documentation**: https://github.com/modelcontextprotocol/python-sdk#fastmcp

### Phase 1 & 2 Components
- **Phase 1 Models**: Stream, RedirectionHost, DeadHost, User, Settings, AuditLog
- **Phase 2 Patterns**: BaseTool, tool decorators, error handling
- **InstanceManager**: Multi-instance client management
- **NPMClient**: HTTP client with authentication

---

**Phase Created**: 2025-10-25
**Phase Completed**: 2025-10-27
**Last Updated**: 2025-10-27
**Status**: ✅ **COMPLETE**
**Sessions Completed**: 4 sessions (17-20)
**Actual LOC**: ~6300 (1800 production + 4500 tests)
**Achieved Coverage**: 86.44% overall (Phase 3 modules: 79%-89%)
**Total Tools After Phase 3**: 27 tools (15 from Phase 2 + 12 new)

---

## Phase 4 Transition

**Next Phase**: Phase 4 - Bulk Operations & Advanced Features
**Phase 4 Document**: `.claude/phases/phase_4.md`
**Phase 4 Summary**: `.claude/PHASE_4_SUMMARY.md`
**Phase 4 Status**: 📋 PLANNED - Ready for Implementation

**Phase 4 Objectives**:
- Implement final PRD tool: `npm_bulk_operations`
- Complete 28/28 tools (100% PRD specification)
- Add advanced filtering and query capabilities
- Configuration export/import (backup/restore)
- Performance optimization for bulk operations

**Estimated Duration**: 2-3 sessions (~6-9 hours)
**Target Start**: Session 21 (planning complete)
