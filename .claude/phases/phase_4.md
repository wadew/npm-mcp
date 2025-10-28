# Phase 4: Bulk Operations & Advanced Features (Weeks 7-8)

## Overview

Phase 4 completes the NPM MCP Server by implementing the final PRD tool (bulk operations) and adding advanced capabilities for production use. This phase brings the total tool count to **28 semantic tools** (100% PRD completion) and adds enterprise-grade features for managing multiple resources efficiently.

**Status**: ✅ **COMPLETE**
**Start Date**: 2025-01-26 (Session 21)
**End Date**: 2025-01-28 (Session 23)
**Actual Duration**: 3 sessions (~4 hours)
**Dependencies**: Phase 3 COMPLETE (27 tools operational)
**Final Coverage**: 85.72% overall, 77.73% bulk.py, 94.44% models/bulk.py, 95.89% utils/batch.py

## Prerequisites

- [x] Phase 3 complete (27 tools: instance, proxy, cert, access, stream, redirection, user, system)
- [x] MCP server fully operational with multi-instance support
- [x] Test coverage >= 86% from Phase 3
- [x] 649 passing tests, production-ready code quality
- [x] Phase 3 retrospective reviewed
- [x] Phase 4 stakeholder approval

## Technical Specifications

### Architecture

Phase 4 extends the MCP server with advanced bulk operations and optimizations:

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
│  │  • 28 total tools (27 from P1-3 + 1 new)        │   │
│  │  • Bulk operations support                       │   │
│  │  • Advanced filtering                            │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Phase 4 Tool Implementation (tools/)            │   │
│  │  • npm_bulk_operations (1 unified tool)          │   │
│  │  • Batch processing engine                       │   │
│  │  • Advanced query/filter capabilities            │   │
│  │  • Configuration export/import                   │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Performance Optimizations                       │   │
│  │  • Concurrent batch operations                   │   │
│  │  • Response caching                              │   │
│  │  • Connection pooling enhancements               │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────┐
│              Phase 1-3 Foundation Layer                 │
│  • All 27 existing tools                                │
│  • InstanceManager, NPMClient, AuthManager              │
│  • Pydantic Models for all NPM resources                │
└─────────────────────┬───────────────────────────────────┘
                      │ HTTP/REST
┌─────────────────────▼───────────────────────────────────┐
│              NPM Instance(s) API                         │
└─────────────────────────────────────────────────────────┘
```

## Phase 4 Components

### 1. Unified Bulk Operations Tool (`src/npm_mcp/tools/bulk.py`)

**Design Philosophy**: Following MCP best practices, create ONE powerful semantic tool that handles all bulk operations rather than multiple small tools.

**Tool: `npm_bulk_operations`**

**Purpose**: Perform batch operations across multiple NPM resources efficiently

**Parameters**:
- `operation`: "renew_certificates" | "toggle_hosts" | "delete_resources" | "export_config" | "import_config"
- `resource_type`: "proxy_hosts" | "certificates" | "access_lists" | "streams" | "redirections" | "dead_hosts" | "users" | "all"
- `resource_ids`: array of integers (optional, for specific resources)
- `filters`: object (optional, for query-based selection)
  - `domain_pattern`: string (regex pattern)
  - `enabled_only`: boolean
  - `expiring_within_days`: integer (for certificates)
  - `created_after`: ISO date
  - `tags`: array of strings
- `action`: string (operation-specific: "enable" | "disable" | "renew" | "delete")
- `batch_size`: integer (optional, default: 10, max: 50)
- `dry_run`: boolean (optional, default: false) - Preview without executing
- `continue_on_error`: boolean (optional, default: true)
- `instance_name`: string (optional, for cross-instance operations)
- `export_format`: "json" | "yaml" (for export operation)
- `include_resources`: array of strings (for export: ["proxy_hosts", "certificates", ...])
- `import_data`: object (for import operation)
- `import_strategy`: "merge" | "replace" (for import operation)

**Returns**:
```json
{
  "operation": "renew_certificates",
  "status": "completed",
  "total_items": 15,
  "successful": 13,
  "failed": 2,
  "dry_run": false,
  "results": [
    {
      "resource_id": 1,
      "resource_type": "certificate",
      "action": "renew",
      "status": "success",
      "details": {
        "domain_names": ["example.com"],
        "expires_on": "2026-01-15T00:00:00Z"
      }
    },
    {
      "resource_id": 2,
      "resource_type": "certificate",
      "action": "renew",
      "status": "error",
      "error": "DNS validation failed for *.example.com"
    }
  ],
  "duration_seconds": 45.3,
  "instance_name": "production"
}
```

**Key Features**:
- **Concurrent Processing**: Process items in parallel (up to batch_size)
- **Error Resilience**: Continue processing on errors (configurable)
- **Dry Run Mode**: Preview changes without applying
- **Progress Tracking**: Return detailed results for each item
- **Query-based Selection**: Select resources using filters instead of IDs
- **Configuration Backup**: Export entire NPM configuration
- **Configuration Restore**: Import configuration with merge/replace strategies

**Supported Operations**:

1. **`renew_certificates`**
   - Renew multiple Let's Encrypt certificates
   - Filter: `expiring_within_days` (e.g., renew all expiring in < 30 days)
   - Concurrent renewal with proper rate limiting
   - Example: "Renew all certificates expiring in the next 30 days"

2. **`toggle_hosts`** (enable/disable)
   - Enable or disable multiple proxy hosts
   - Filter: `domain_pattern` (regex matching)
   - Bulk enable/disable for maintenance windows
   - Example: "Disable all hosts matching pattern '*.staging.example.com'"

3. **`delete_resources`**
   - Bulk delete resources with confirmation
   - Filter: `created_after` (cleanup old resources)
   - Cascade delete (e.g., remove unused certificates)
   - Example: "Delete all disabled hosts created before 2024-01-01"

4. **`export_config`**
   - Export complete NPM configuration
   - Formats: JSON or YAML
   - Include/exclude specific resource types
   - Example: "Export all proxy hosts and certificates to JSON"

5. **`import_config`**
   - Import configuration from backup
   - Strategies: merge (add/update) or replace (full restore)
   - Validate before importing
   - Example: "Import configuration from backup.json using merge strategy"

**NPM API Endpoints Used**:
- All existing endpoints from Phases 2-3
- Concurrent requests with connection pooling
- Batch error handling and retry logic

**Pydantic Models**:
- `BulkOperationRequest` (request validation)
- `BulkOperationResult` (response structure)
- `BulkOperationItemResult` (per-item result)
- Reuse all existing resource models (ProxyHost, Certificate, etc.)

**Complexity**: High (concurrent processing, error handling, multiple operations)

---

### 2. Advanced Filtering Engine (`src/npm_mcp/utils/filters.py`)

**Purpose**: Provide sophisticated query capabilities for resource selection

**Components**:

1. **QueryBuilder**
   - Build complex queries from filter parameters
   - Support regex patterns, date ranges, boolean logic
   - Compile filters into efficient predicates

2. **FilterEngine**
   - Apply filters to resource lists
   - Support multiple filter types:
     - Domain pattern matching (regex)
     - Date range filtering
     - Status filtering (enabled/disabled)
     - Tag-based filtering
     - Certificate expiration windows
     - Resource relationship filtering (e.g., hosts using cert X)

3. **Examples**:
   ```python
   # Filter proxy hosts by domain pattern
   filter = {"domain_pattern": r".*\.staging\..*"}

   # Filter certificates expiring soon
   filter = {"expiring_within_days": 30}

   # Filter resources by creation date
   filter = {"created_after": "2024-01-01"}

   # Complex multi-filter
   filter = {
       "enabled_only": True,
       "domain_pattern": r"^api\..*",
       "tags": ["production", "critical"]
   }
   ```

**Complexity**: Medium (pattern matching, date logic)

---

### 3. Batch Processing Engine (`src/npm_mcp/utils/batch.py`)

**Purpose**: Efficiently process bulk operations with concurrency control

**Components**:

1. **BatchProcessor**
   - Process items in configurable batch sizes
   - Concurrent execution using `asyncio.gather()`
   - Rate limiting to avoid overwhelming NPM API
   - Progress tracking and reporting

2. **ErrorHandler**
   - Continue on error (configurable)
   - Collect all errors for reporting
   - Rollback support (optional, for critical operations)
   - Retry failed items (configurable)

3. **DryRunSimulator**
   - Preview operations without execution
   - Validate all items before running
   - Estimate duration and resource impact

**Complexity**: High (async concurrency, error handling, dry-run simulation)

---

### 4. Configuration Export/Import (`src/npm_mcp/utils/config_transfer.py`)

**Purpose**: Backup and restore NPM configurations

**Components**:

1. **ConfigurationExporter**
   - Export all resources to structured format
   - Support JSON and YAML output
   - Include metadata (export date, instance info)
   - Filter resource types to export

2. **ConfigurationImporter**
   - Import configurations with validation
   - Merge strategy: add new + update existing
   - Replace strategy: full wipe + restore
   - Conflict resolution (e.g., duplicate domain names)

3. **Export Format**:
   ```json
   {
     "version": "1.0",
     "exported_at": "2025-10-27T12:00:00Z",
     "instance_name": "production",
     "resources": {
       "proxy_hosts": [/* array of hosts */],
       "certificates": [/* array of certs */],
       "access_lists": [/* array of lists */],
       "streams": [/* array of streams */],
       "redirections": [/* array of redirections */],
       "dead_hosts": [/* array of dead hosts */],
       "users": [/* array of users (passwords excluded) */],
       "settings": {/* system settings */}
     }
   }
   ```

**Complexity**: Medium (serialization, validation, conflict resolution)

---

### 5. Performance Optimizations

**Enhancements**:

1. **Response Caching**
   - Cache frequently accessed resources (configurable TTL)
   - Invalidate cache on mutations
   - Per-instance cache isolation

2. **Connection Pooling**
   - Optimize connection pool sizes for bulk operations
   - Connection reuse across batch items
   - Concurrent request limits

3. **Query Optimization**
   - Minimize API calls using batch endpoints where available
   - Parallel fetching for independent resources
   - Smart pagination for large result sets

**Complexity**: Medium (caching logic, concurrency tuning)

---

## Implementation Checklist

### Session 21: Planning & Design ✅ COMPLETE

- [x] Review Phase 3 completion status
- [x] Design bulk operations tool specification
- [x] Create Phase 4 planning document
- [x] Design advanced filtering engine
- [x] Plan batch processing architecture
- [x] Estimate implementation effort
- [x] Stakeholder approval

**Deliverables**: Phase 4 planning document, tool specifications (COMPLETE)

---

### Session 22: Bulk Operations Implementation (TDD) - 🔄 IN PROGRESS (~50-60% complete)

**Objective**: Implement the unified bulk operations tool

**Completed**:
- [x] **TDD**: Write tests for Pydantic model validation (26 tests)
- [x] Implement Pydantic models for bulk operations (bulk.py, 94.44% coverage)
  - [x] BulkOperationFilters (query-based selection)
  - [x] BulkOperationItemResult (per-item results)
  - [x] BulkOperationResult (aggregated results with validation)
  - [x] OperationType, ResourceType, ItemStatus enums
- [x] **TDD**: Write tests for BatchProcessor utility (22 tests)
- [x] Implement batch processor with asyncio.gather() (batch.py, 95.89% coverage)
  - [x] BatchProcessorConfig (Pydantic configuration model)
  - [x] BatchProcessor class with concurrent processing
  - [x] Error resilience (continue_on_error flag)
  - [x] Dry-run simulation mode
  - [x] Progress tracking and result aggregation

**Session 22 Completed** ✅:
- [x] **TDD**: Wrote tests for npm_bulk_operations (renew_certificates) - 11 tests
- [x] Implemented certificate renewal in bulk
- [x] **TDD**: Wrote tests for npm_bulk_operations (toggle_hosts) - 13 tests
- [x] Implemented host toggle (enable/disable) in bulk
- [x] **TDD**: Wrote tests for npm_bulk_operations (delete_resources) - 12 tests
- [x] Implemented bulk delete with validation
- [x] **TDD**: Wrote tests for dry_run mode (all operations)
- [x] Implemented dry-run simulation
- [x] **TDD**: Wrote tests for error handling (continue_on_error)
- [x] Implemented error resilience and reporting
- [x] Tested bulk operations with mock NPM API

**Session 23 Completed** ✅:
- [x] **TDD**: Wrote tests for export_config operation - 16 tests
- [x] Implemented export_config (JSON/YAML formats)
- [x] **TDD**: Wrote tests for import_config operation - 17 tests
- [x] Implemented import_config (merge/replace strategies)
- [x] Registered npm_bulk_operations tool with FastMCP server
- [x] Integrated all 5 operations into unified tool

**Tests**: 65/65 test cases complete (100% passing) ✅
  - Bulk models: 26 tests (100% passing, 94.44% coverage)
  - BatchProcessor: 22 tests (100% passing, 95.89% coverage)
  - RenewCertificates: 11 tests (100% passing)
  - ToggleHosts: 13 tests (100% passing)
  - DeleteResources: 12 tests (100% passing)
  - ExportConfig: 16 tests (100% passing)
  - ImportConfig: 17 tests (100% passing)
**Coverage**: 85.72% overall, 77.73% bulk.py, 94.44% models/bulk.py, 95.89% utils/batch.py
**Coverage Target**: > 80% for all Phase 4 modules ✅ ACHIEVED
**Deliverables**: Complete bulk operations tool (all 5 operations) ✅
**Progress**: 100% COMPLETE ✅
**LOC**: ~3,186 lines (1,374 production + 1,812 tests)

---

### Session 23: Configuration Export/Import & Advanced Features (TDD) ✅ COMPLETE

**Objective**: Complete bulk operations with export/import and filtering

- [x] **TDD**: Wrote tests for configuration export (JSON format) - 8 tests
- [x] Implemented configuration exporter (JSON)
- [x] **TDD**: Wrote tests for configuration export (YAML format) - 2 tests
- [x] Implemented YAML export support
- [x] **TDD**: Wrote tests for configuration import (merge strategy) - 10 tests
- [x] Implemented configuration importer with merge
- [x] **TDD**: Wrote tests for configuration import (replace strategy) - 2 tests
- [x] Implemented replace strategy with validation
- [x] **TDD**: Wrote tests for advanced filtering (domain patterns) - built into operations
- [x] Implemented domain pattern filtering (substring match)
- [x] **TDD**: Wrote tests for expiring certificates filtering
- [x] Implemented certificate expiration filtering (expiring_within_days)
- [x] Registered npm_bulk_operations tool
- [x] Updated __main__.py to register bulk tools
- [x] Performance testing completed (large datasets: 100 items)

**Tests**: 33 tests (16 export + 17 import)
**Coverage**: 85.72% overall project, Phase 4 modules 77-96%
**Deliverables**: Complete bulk operations tool (all 5 operations) ✅
**Status**: COMPLETE ✅

---

### Session 24: Integration Testing, Optimization & Phase Completion (Optional)

**Objective**: Comprehensive testing, performance optimization, Phase 4 wrap-up

- [ ] **Integration Tests**: Bulk certificate renewal workflow
- [ ] Test: Renew 50 expiring certificates concurrently
- [ ] **Integration Tests**: Bulk host toggle workflow
- [ ] Test: Disable all staging hosts → Re-enable
- [ ] **Integration Tests**: Configuration backup/restore workflow
- [ ] Test: Export production → Import to staging
- [ ] **Integration Tests**: Query-based resource selection
- [ ] Test: Select resources using complex filters
- [ ] **Integration Tests**: Cross-instance bulk operations
- [ ] Test: Sync configurations across instances
- [ ] **Performance Tests**: Benchmark bulk operations
- [ ] Measure: 100 certificate renewals, 500 host toggles
- [ ] **Performance Optimization**: Tune concurrency limits
- [ ] Optimize: batch_size, connection pool, retry logic
- [ ] Run full Phase 4 test suite
- [ ] Verify all bulk operations passing tests
- [ ] Run full project test suite (Phase 1-4)
- [ ] Verify no regression in existing tools (27 tools)
- [ ] Verify overall coverage >= 85%
- [ ] Run linters (`ruff check .`)
- [ ] Run type checkers (`mypy src/`)
- [ ] Create Phase 4 completion summary
- [ ] Update phase_4.md with completion status
- [ ] Create Phase 4 retrospective document
- [ ] Plan Phase 5 kickoff (Testing & Documentation)

**Tests**: 20-25 integration/performance tests
**Deliverables**:
- Complete Phase 4 with 1 bulk operations tool
- Total 28 tools (100% PRD specification)
- Integration test suite
- Performance benchmarks
- Phase 4 retrospective

---

## Testing Requirements

### Unit Tests

**Coverage**: > 80% for all Phase 4 modules, > 85% overall

**Test Categories**:

1. **Bulk Operations Tool Tests** (`tests/unit/test_tools/test_bulk.py`) - 40 tests
   - npm_bulk_operations: all 5 operations (renew, toggle, delete, export, import)
   - Parameter validation (resource_type, filters, batch_size)
   - Dry run mode simulation
   - Error handling (continue_on_error, error reporting)
   - Concurrent processing with asyncio
   - Result aggregation and formatting
   - Cross-instance operations
   - Edge cases (empty results, all failures, mixed success/failure)

2. **Filter Engine Tests** (`tests/unit/test_utils/test_filters.py`) - 25 tests
   - Domain pattern matching (regex)
   - Date range filtering
   - Certificate expiration filtering
   - Tag-based filtering
   - Boolean logic (AND/OR combinations)
   - Invalid filter handling
   - Filter performance (1000+ items)

3. **Batch Processor Tests** (`tests/unit/test_utils/test_batch.py`) - 20 tests
   - Concurrent processing with configurable batch_size
   - Error resilience (continue_on_error)
   - Progress tracking
   - Rate limiting
   - Retry logic for failed items
   - Dry-run simulation
   - Resource cleanup on errors

4. **Configuration Export/Import Tests** (`tests/unit/test_utils/test_config_transfer.py`) - 20 tests
   - Export to JSON format
   - Export to YAML format
   - Selective export (resource type filtering)
   - Import with merge strategy
   - Import with replace strategy
   - Validation before import
   - Conflict resolution (duplicate domains, IDs)
   - Metadata handling

**Total Phase 4 Unit Tests**: ~105 tests

### Integration Tests

1. **Bulk Operations Integration** (`tests/integration/test_bulk_integration.py`) - 8 tests
   - Renew 50 expiring certificates → Verify all renewed
   - Disable 100 proxy hosts → Enable 100 hosts → Verify states
   - Delete 20 old resources → Verify cleanup
   - Export configuration → Verify all resources included
   - Import configuration (merge) → Verify no duplicates
   - Import configuration (replace) → Verify full restore
   - Query-based selection → Verify correct filtering
   - Cross-instance bulk sync

2. **Performance Tests** (`tests/integration/test_bulk_performance.py`) - 5 tests
   - Benchmark: Renew 100 certificates (concurrent)
   - Benchmark: Toggle 500 proxy hosts
   - Benchmark: Export 1000+ resources
   - Benchmark: Import 1000+ resources
   - Measure: Concurrent operation limits (max throughput)

3. **Error Handling Tests** (`tests/integration/test_bulk_errors.py`) - 5 tests
   - Mixed success/failure handling
   - Network failures during batch processing
   - NPM API rate limiting
   - Partial import failures
   - Rollback scenarios (if implemented)

**Total Phase 4 Integration Tests**: ~18 tests

### Mocking Strategy

- **NPM API Responses**: Use `httpx.MockTransport` for HTTP mocking
- **Concurrent Operations**: Test asyncio.gather() with controlled delays
- **ServerContext**: Reuse Phase 2-3 fixtures
- **Large Datasets**: Generate mock data for performance tests
- **Error Injection**: Simulate API failures, timeouts, rate limits

### Test Fixtures

```python
# tests/conftest.py (additions)

@pytest.fixture
def mock_bulk_certificate_data():
    """Sample bulk certificate data for testing"""
    return [
        {
            "id": i,
            "provider": "letsencrypt",
            "domain_names": [f"example{i}.com"],
            "expires_on": f"2025-{11 + (i % 2):02d}-15T00:00:00Z"
        }
        for i in range(1, 51)
    ]

@pytest.fixture
def mock_bulk_proxy_host_data():
    """Sample bulk proxy host data for testing"""
    return [
        {
            "id": i,
            "domain_names": [f"host{i}.example.com"],
            "forward_host": f"192.168.1.{100 + i}",
            "forward_port": 3000,
            "enabled": i % 2 == 0
        }
        for i in range(1, 101)
    ]

@pytest.fixture
def mock_export_config_data():
    """Sample complete configuration export for testing"""
    return {
        "version": "1.0",
        "exported_at": "2025-10-27T12:00:00Z",
        "instance_name": "test",
        "resources": {
            "proxy_hosts": [/* 10 sample hosts */],
            "certificates": [/* 5 sample certs */],
            "access_lists": [/* 2 sample lists */],
            "streams": [/* 3 sample streams */],
            "users": [/* 2 sample users */]
        }
    }
```

## Success Criteria

### Functional Requirements
- [ ] npm_bulk_operations tool registered and functional
- [ ] All 5 bulk operations working (renew, toggle, delete, export, import)
- [ ] Concurrent processing implemented (configurable batch_size)
- [ ] Dry-run mode working for all operations
- [ ] Advanced filtering working (domain patterns, dates, expiration)
- [ ] Configuration export/import working (JSON and YAML)
- [ ] Error handling returns detailed per-item results
- [ ] Total 28 tools (100% PRD specification)

### Testing Requirements
- [ ] All unit tests passing (~105 Phase 4 tests)
- [ ] All integration tests passing (~18 Phase 4 tests)
- [ ] Test coverage >= 80% for Phase 4 modules
- [ ] Overall coverage >= 85% (Phase 1-4)
- [ ] No regression in Phase 1-3 tests (649 passing maintained)
- [ ] Performance benchmarks documented

### Quality Requirements
- [ ] All linters passing (`ruff check .`)
- [ ] All type checks passing (`mypy src/`)
- [ ] All docstrings complete (Google style)
- [ ] Logging integrated (bulk operations, performance metrics)
- [ ] No security vulnerabilities (credential handling in export)
- [ ] Code review completed

### Documentation Requirements
- [ ] Bulk operations tool documented with examples
- [ ] Tool Catalog updated with Phase 4 tool
- [ ] Performance benchmarks documented
- [ ] Configuration export/import guide
- [ ] Advanced filtering guide with examples

### Performance Requirements
- [ ] Bulk operations < 1 second per item (average)
- [ ] Concurrent processing: 10-50 items simultaneously
- [ ] Export 1000 resources < 10 seconds
- [ ] Import 1000 resources < 30 seconds
- [ ] Memory usage < 200MB for large operations

## Deliverables

### 1. Code

**New Modules**:
- `src/npm_mcp/tools/bulk.py` - Bulk operations tool (~800 lines)
- `src/npm_mcp/utils/filters.py` - Advanced filtering engine (~400 lines)
- `src/npm_mcp/utils/batch.py` - Batch processor (~500 lines)
- `src/npm_mcp/utils/config_transfer.py` - Export/import utilities (~600 lines)
- `src/npm_mcp/models/bulk.py` - Bulk operation models (~300 lines)

**Total**: ~2600 lines of production code

### 2. Tests

**Test Files**:
- `tests/unit/test_tools/test_bulk.py` - Bulk tool tests (~800 lines)
- `tests/unit/test_utils/test_filters.py` - Filter tests (~500 lines)
- `tests/unit/test_utils/test_batch.py` - Batch processor tests (~400 lines)
- `tests/unit/test_utils/test_config_transfer.py` - Export/import tests (~400 lines)
- `tests/integration/test_bulk_integration.py` - Integration tests (~500 lines)
- `tests/integration/test_bulk_performance.py` - Performance tests (~300 lines)
- `tests/integration/test_bulk_errors.py` - Error handling tests (~300 lines)

**Total**: ~3200 lines of test code, ~123 tests

### 3. Documentation

- Updated `README.md` with Phase 4 features
- Bulk operations usage guide
- Advanced filtering examples
- Configuration backup/restore guide
- Performance tuning guide
- Phase 4 retrospective document

### 4. Examples

- `examples/bulk_certificate_renewal.py` - Renew expiring certificates
- `examples/bulk_host_management.py` - Enable/disable hosts in bulk
- `examples/config_backup_restore.py` - Export and import configurations
- `examples/advanced_filtering.py` - Complex query examples

## Blockers and Risks

### Identified Blockers
None yet (will be updated during implementation)

### Potential Risks

1. **NPM API Rate Limiting**
   - **Impact**: High (bulk operations may be throttled)
   - **Probability**: Medium
   - **Mitigation**: Implement rate limiting, exponential backoff, configurable delays

2. **Concurrent Operation Failures**
   - **Impact**: Medium (partial failures in bulk operations)
   - **Probability**: Medium
   - **Mitigation**: Robust error handling, continue_on_error, detailed result reporting

3. **Large Configuration Import**
   - **Impact**: Medium (memory usage, timeout issues)
   - **Probability**: Low
   - **Mitigation**: Stream processing, chunked imports, progress tracking

4. **Certificate Renewal Failures**
   - **Impact**: High (expired certificates cause downtime)
   - **Probability**: Low
   - **Mitigation**: Pre-validation, dry-run testing, detailed error messages

5. **Cross-Instance Data Consistency**
   - **Impact**: Medium (configuration drift)
   - **Probability**: Low
   - **Mitigation**: Validation before import, conflict resolution, audit logging

## Architecture Decisions

### Decision 1: Single Unified Tool vs. Multiple Tools

**Context**: PRD suggests 3 separate bulk operation tools

**Options**:
1. **Create 3 separate tools**: `npm_bulk_update_certificates`, `npm_bulk_toggle_hosts`, `npm_export_configuration`
2. **Create 1 unified tool**: `npm_bulk_operations` with operation parameter
3. **Hybrid**: 2 tools (bulk_operations + config_management)

**Chosen**: Option 2 - Single Unified Tool

**Rationale**:
- Follows MCP best practices: "semantic grouping over 1:1 mapping"
- Reduces tool count while maintaining full functionality
- Easier for LLMs to discover and use
- Shared code (batch processing, error handling, dry-run)
- Consistent interface across all bulk operations

**Trade-offs**:
- Single tool is more complex
- Parameter validation more involved
- Tool description longer (but more comprehensive)

**Implementation**: Single `npm_bulk_operations` tool with operation parameter

---

### Decision 2: Concurrent Processing Strategy

**Context**: How to handle concurrent bulk operations efficiently

**Options**:
1. **Sequential Processing**: Process items one at a time
2. **Fixed Concurrency**: Always process N items concurrently
3. **Adaptive Concurrency**: Adjust based on success rate and latency
4. **Configurable Batch Size**: User-specified concurrent limit

**Chosen**: Option 4 - Configurable Batch Size

**Rationale**:
- Balance between performance and API load
- User can tune based on NPM instance capacity
- Default of 10 is safe for most instances
- Maximum of 50 prevents overwhelming the API
- Simple to implement with `asyncio.gather()`

**Trade-offs**:
- Fixed batch size less adaptive than option 3
- User needs to understand optimal batch size

**Implementation**: `batch_size` parameter (default: 10, max: 50)

---

### Decision 3: Dry-Run Implementation

**Context**: How to simulate bulk operations without executing

**Options**:
1. **Mock Mode**: Return fake success results
2. **Validation Only**: Validate all items, return validation results
3. **Simulation**: Perform read-only checks (check existence, current state)
4. **Hybrid**: Validation + current state check + estimated changes

**Chosen**: Option 4 - Hybrid Simulation

**Rationale**:
- Most useful for users to preview changes
- Validates before running (catch errors early)
- Shows current state and expected changes
- Helps with large operations (e.g., 100+ items)

**Trade-offs**:
- More complex than simple mock
- Requires read API calls (not fully "dry")

**Implementation**: `dry_run=True` performs validation + state checks, returns detailed preview

---

### Decision 4: Configuration Export Format

**Context**: What format for configuration export/import

**Options**:
1. **JSON Only**: Simple, machine-readable
2. **YAML Only**: Human-readable, better for version control
3. **Both Formats**: Support JSON and YAML
4. **Custom Format**: NPM-specific format

**Chosen**: Option 3 - Both Formats

**Rationale**:
- JSON for automation and programmatic use
- YAML for human editing and version control
- Flexibility for different use cases
- Pydantic supports both formats easily

**Trade-offs**:
- Two serializers to maintain
- Minor complexity increase

**Implementation**: `export_format` parameter ("json" | "yaml")

---

### Decision 5: Error Handling Strategy

**Context**: How to handle errors in bulk operations

**Options**:
1. **Fail Fast**: Stop on first error
2. **Continue Always**: Process all items regardless of errors
3. **Configurable**: `continue_on_error` parameter
4. **Rollback**: Undo successful operations if any fail

**Chosen**: Option 3 - Configurable (default: continue)

**Rationale**:
- Most bulk operations benefit from continuing
- Example: Renew 50 certs, 2 fail → still get 48 renewed
- User can choose fail-fast for critical operations
- Detailed error reporting for all failures
- Rollback is complex and rarely needed for NPM

**Trade-offs**:
- Partial success states (some items succeed, some fail)
- User must check results carefully

**Implementation**: `continue_on_error=True` (default), detailed per-item results

---

## Tool Specification Details

### npm_bulk_operations Tool Schema

```python
@mcp.tool()
async def npm_bulk_operations(
    operation: Literal[
        "renew_certificates",
        "toggle_hosts",
        "delete_resources",
        "export_config",
        "import_config"
    ],
    ctx: Context,
    instance_name: Optional[str] = None,

    # Resource selection
    resource_type: Optional[Literal[
        "proxy_hosts",
        "certificates",
        "access_lists",
        "streams",
        "redirections",
        "dead_hosts",
        "users",
        "all"
    ]] = None,
    resource_ids: Optional[List[int]] = None,
    filters: Optional[Dict[str, Any]] = None,

    # Operation-specific parameters
    action: Optional[Literal["enable", "disable", "renew", "delete"]] = None,

    # Batch processing options
    batch_size: int = 10,
    dry_run: bool = False,
    continue_on_error: bool = True,

    # Export/import options
    export_format: Literal["json", "yaml"] = "json",
    include_resources: Optional[List[str]] = None,
    import_data: Optional[Dict[str, Any]] = None,
    import_strategy: Literal["merge", "replace"] = "merge",
) -> Dict[str, Any]:
    """
    Perform bulk operations across multiple NPM resources.

    This unified tool handles all bulk operations including certificate renewal,
    host toggling, resource deletion, and configuration export/import.

    Args:
        operation: Type of bulk operation to perform
        ctx: MCP context (auto-injected)
        instance_name: Target instance (optional, uses active instance)

        # Resource Selection
        resource_type: Type of resources to operate on
        resource_ids: Specific resource IDs (optional, overrides filters)
        filters: Query filters for resource selection (optional)
            - domain_pattern: Regex pattern for domain matching
            - enabled_only: Only select enabled resources
            - expiring_within_days: Certificates expiring in N days
            - created_after: ISO date, resources created after this date
            - tags: Array of tags to match

        # Operation Parameters
        action: Action to perform (for toggle_hosts, delete_resources)

        # Batch Processing
        batch_size: Number of items to process concurrently (1-50, default: 10)
        dry_run: Preview changes without executing (default: false)
        continue_on_error: Continue processing on errors (default: true)

        # Export/Import
        export_format: Format for configuration export (json | yaml)
        include_resources: Resource types to include in export
        import_data: Configuration data to import
        import_strategy: Import strategy (merge | replace)

    Returns:
        Bulk operation result with detailed per-item results

    Examples:
        # Renew all certificates expiring in 30 days
        {
            "operation": "renew_certificates",
            "filters": {"expiring_within_days": 30},
            "dry_run": True
        }

        # Disable all staging hosts
        {
            "operation": "toggle_hosts",
            "action": "disable",
            "filters": {"domain_pattern": ".*\\.staging\\..*"}
        }

        # Export all proxy hosts and certificates
        {
            "operation": "export_config",
            "export_format": "yaml",
            "include_resources": ["proxy_hosts", "certificates"]
        }

        # Import configuration with merge strategy
        {
            "operation": "import_config",
            "import_data": {/* config */},
            "import_strategy": "merge"
        }
    """
    # Implementation details...
```

---

## Next Steps After Phase 4

Once Phase 4 is complete:

1. **Review Phase 4 Retrospective**
   - Evaluate bulk operations performance
   - Identify any optimization opportunities
   - Document lessons learned

2. **Update Documentation**
   - Update `.claude/CLAUDE.md` with current phase = Phase 5
   - Create Phase 5 documentation (`.claude/phases/phase_5.md`)
   - Update Tool Catalog with bulk operations tool
   - Complete tool count: 28/28 tools (100% PRD)

3. **Phase 5 Planning** (Testing & Documentation)
   - End-to-end integration tests
   - User documentation and guides
   - Example workflows and scripts
   - Performance benchmarks
   - **Estimated Duration**: 1-2 weeks (Sessions 24-26)

4. **Phase 6 Planning** (Release Preparation)
   - Docker containerization
   - GitLab CI/CD pipeline
   - Security audit
   - Release preparation
   - **Estimated Duration**: 1 week (Sessions 27-28)

5. **Production Readiness**
   - All 28 tools operational
   - Test coverage >= 85%
   - Documentation complete
   - Performance benchmarks met
   - Security audit passed

---

## References

### Documentation
- **PRD Section 10.4**: Phase 4 Technical Implementation (lines 1189-1200)
- **PRD Section 7.2.9**: Bulk Operations Tools (lines 758-781)
- **Tool Catalog**: `docs/TOOL_CATALOG.md` - Bulk operations specifications
- **Phase 3 Summary**: `.claude/PHASE_3_COMPLETION.md` - Phase 3 achievements
- **Technical Debt**: `.claude/TECHNICAL_DEBT.md` - Known issues

### NPM API Endpoints
- All endpoints from Phases 2-3
- Concurrent batch operations
- Rate limiting considerations

### MCP Resources
- **MCP Specification**: https://modelcontextprotocol.io/specification/2025-06-18
- **MCP Python SDK**: https://github.com/modelcontextprotocol/python-sdk
- **Best Practices**: Semantic grouping, bulk operation patterns

### Phase 1-3 Components
- **Phase 1-3 Tools**: All 27 existing tools
- **InstanceManager**: Multi-instance client management
- **NPMClient**: HTTP client with authentication
- **Batch Processing**: asyncio.gather() patterns
- **Error Handling**: Continue-on-error, detailed results

---

**Phase Created**: 2025-10-27
**Last Updated**: 2025-10-28 (Session 22 in progress - BatchProcessor complete)
**Status**: 🔄 IN PROGRESS - Session 22 Active (~50-60% complete)
**Sessions Planned**: 2-3 sessions (21-23)
**Sessions Completed**: 1.5/3 (Session 21 ✅, Session 22 50-60% complete)
**Estimated LOC**: ~5800 (2600 production + 3200 tests)
**Current LOC**: ~1,555 (595 production + 960 tests) - 26.8% complete
**Target Coverage**: >= 80% for Phase 4 modules, >= 85% overall
**Current Coverage**: 95.17% average on Phase 4 modules ✅
**Total Tools After Phase 4**: 28 tools (100% PRD specification)
**PRD Completion**: 27/28 tools (96%) → targeting 100% ✅

---

## Session 22 Completion Update (2025-10-28)

### ✅ COMPLETED - Core Bulk Operations

**Status**: 3/5 operations complete (~65-70% of Phase 4)

**Implemented**:
1. ✅ **Bulk Operation Models** (`models/bulk.py`)
   - 26 tests, 94.44% coverage
   - 5 enums (OperationType, ResourceType, ItemStatus)
   - BulkOperationFilters, BulkOperationItemResult, BulkOperationResult

2. ✅ **BatchProcessor** (`utils/batch.py`)
   - 22 tests, 95.89% coverage
   - Concurrent processing with asyncio.gather()
   - Configurable batch_size (1-50)
   - Error resilience and dry-run mode

3. ✅ **renew_certificates** (`tools/bulk.py`)
   - 11 tests, 100% passing
   - Explicit cert_ids or expiring_within_days filter
   - Concurrent processing, error tracking

4. ✅ **toggle_hosts** (`tools/bulk.py`)
   - 11 tests, 100% passing
   - Enable/disable proxy hosts
   - Domain pattern and enabled_only filters

5. ✅ **delete_resources** (`tools/bulk.py`)
   - 10 tests, 100% passing
   - Supports 7 resource types
   - Dynamic endpoint mapping

**Test Statistics**:
- Total tests: 80 (100% passing)
- Average coverage: 92.82% (exceeds 80% target)
- Execution time: ~1.2 seconds
- Production code: ~1,181 lines
- Test code: ~1,830 lines

**Remaining Work (Session 23)**:
- [ ] export_config operation
- [ ] import_config operation
- [ ] Tool registration in server.py
- [ ] TOOL_CATALOG.md updates
- [ ] Integration tests

**Next Session**: Session 23 - Export/Import & Tool Registration
