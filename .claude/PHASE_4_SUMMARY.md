# Phase 4 Summary - Bulk Operations & Advanced Features

**Status**: 📋 PLANNED - READY FOR IMPLEMENTATION
**Created**: 2025-10-27 (Session 21)
**Estimated Duration**: 2-3 sessions (~6-9 hours)
**Target**: Complete PRD with 28/28 tools (100%)

---

## Quick Reference

### What's Being Built

**1 Unified Bulk Operations Tool** that handles:
- ✅ Certificate renewal (bulk, query-based)
- ✅ Host management (enable/disable in bulk)
- ✅ Resource deletion (bulk with filters)
- ✅ Configuration export (JSON/YAML)
- ✅ Configuration import (merge/replace strategies)

### Why This Design?

Following MCP best practices: **semantic grouping over 1:1 API mapping**
- Single powerful tool instead of 3 separate tools
- Shared infrastructure (batch processing, error handling, dry-run)
- Easier for LLMs to discover and use
- Consistent interface across all bulk operations

---

## Tool Specification

### `npm_bulk_operations`

**Core Parameters**:
```python
operation: "renew_certificates" | "toggle_hosts" | "delete_resources" | "export_config" | "import_config"
resource_type: "proxy_hosts" | "certificates" | "access_lists" | "streams" | etc.
resource_ids: [1, 2, 3, ...]  # Optional, can use filters instead
filters: {
    domain_pattern: ".*\\.staging\\..*",
    enabled_only: true,
    expiring_within_days: 30,
    created_after: "2024-01-01"
}
batch_size: 10  # Concurrent processing (1-50)
dry_run: false  # Preview without executing
continue_on_error: true  # Keep going on failures
```

**Example Usage**:

```json
// Renew all certificates expiring in 30 days
{
  "operation": "renew_certificates",
  "filters": {"expiring_within_days": 30},
  "batch_size": 20,
  "dry_run": true
}

// Disable all staging hosts
{
  "operation": "toggle_hosts",
  "action": "disable",
  "filters": {"domain_pattern": ".*\\.staging\\..*"},
  "continue_on_error": true
}

// Export all proxy hosts and certificates
{
  "operation": "export_config",
  "export_format": "yaml",
  "include_resources": ["proxy_hosts", "certificates"]
}

// Import configuration with merge strategy
{
  "operation": "import_config",
  "import_data": {/* config */},
  "import_strategy": "merge"
}
```

---

## Key Features

### 1. Concurrent Processing
- Process 10-50 items in parallel (configurable)
- Uses `asyncio.gather()` for efficiency
- Rate limiting to protect NPM API
- Progress tracking and reporting

### 2. Query-Based Selection
- Select resources using filters instead of IDs
- Regex domain pattern matching
- Date range filtering
- Certificate expiration windows
- Tag-based filtering

### 3. Dry-Run Mode
- Preview changes without executing
- Validate all items before running
- Show current state + expected changes
- Essential for large operations (100+ items)

### 4. Error Resilience
- Continue processing on failures (configurable)
- Detailed per-item results
- Example: Renew 50 certs, 2 fail → still get 48 renewed
- Comprehensive error reporting

### 5. Configuration Backup/Restore
- Export entire NPM configuration
- Formats: JSON (automation) or YAML (human-readable)
- Import strategies: merge (add/update) or replace (full restore)
- Validation and conflict resolution

---

## Implementation Roadmap

### Session 22: Core Bulk Operations (3-4 hours)
**Focus**: Implement renew, toggle, delete operations

- [ ] Pydantic models for bulk operations
- [ ] Batch processor with asyncio.gather()
- [ ] Certificate renewal in bulk
- [ ] Host toggle (enable/disable) in bulk
- [ ] Bulk delete with validation
- [ ] Dry-run simulation
- [ ] Error resilience (continue_on_error)
- [ ] 35-40 unit tests
- [ ] > 80% coverage

**Deliverables**: Functional bulk operations (3 of 5 operations)

---

### Session 23: Export/Import & Filtering (3-4 hours)
**Focus**: Complete export/import, add advanced filtering

- [ ] Configuration exporter (JSON/YAML)
- [ ] Configuration importer (merge/replace)
- [ ] Advanced filtering engine (regex, dates, expiration)
- [ ] QueryBuilder and FilterEngine
- [ ] 30-35 unit tests
- [ ] Integration tests (export → import workflows)
- [ ] Performance testing (100+ items)

**Deliverables**: Complete bulk operations tool (all 5 operations)

---

### Session 24: Integration & Optimization (2-3 hours, optional)
**Focus**: Comprehensive testing, performance tuning

- [ ] Integration tests (all bulk workflows)
- [ ] Performance benchmarks (100+ certs, 500+ hosts)
- [ ] Optimize concurrency limits
- [ ] Full regression testing
- [ ] Phase 4 completion documentation

**Deliverables**: Production-ready bulk operations, Phase 4 complete

---

## Technical Components

### 1. Batch Processor (`utils/batch.py`)
- Concurrent execution (asyncio.gather)
- Configurable batch_size
- Rate limiting
- Error collection and aggregation
- Dry-run simulation
- **Complexity**: High

### 2. Filter Engine (`utils/filters.py`)
- Regex domain pattern matching
- Date range filtering
- Certificate expiration filtering
- Boolean logic (AND/OR)
- Efficient predicate compilation
- **Complexity**: Medium

### 3. Config Export/Import (`utils/config_transfer.py`)
- JSON/YAML serialization
- Selective resource filtering
- Merge/replace strategies
- Conflict resolution
- Validation before import
- **Complexity**: Medium

---

## Architecture Decisions

### 1. Single Unified Tool ✅
**Why**: MCP best practices favor semantic grouping
**Impact**: 1 tool instead of 3, easier to use

### 2. Configurable Batch Size ✅
**Why**: Tune based on NPM instance capacity
**Impact**: Default 10, max 50, simple to implement

### 3. Both JSON and YAML ✅
**Why**: JSON for automation, YAML for humans
**Impact**: Flexibility for different use cases

### 4. Continue-on-Error ✅
**Why**: Most bulk operations benefit from partial completion
**Impact**: More resilient, detailed error reporting

### 5. Dry-Run Mode ✅
**Why**: Preview changes for large operations
**Impact**: Validate before executing, reduce mistakes

---

## Test Strategy

### Unit Tests (105 tests)
1. **Bulk Operations** (40 tests)
   - All 5 operations
   - Parameter validation
   - Dry-run mode
   - Error handling
   - Concurrent processing

2. **Filter Engine** (25 tests)
   - Regex matching
   - Date ranges
   - Expiration windows
   - Boolean logic

3. **Batch Processor** (20 tests)
   - Concurrency control
   - Error resilience
   - Rate limiting
   - Progress tracking

4. **Config Transfer** (20 tests)
   - JSON/YAML formats
   - Merge/replace strategies
   - Validation
   - Conflicts

### Integration Tests (18 tests)
1. **Bulk Workflows** (8 tests)
   - Renew 50 certificates
   - Toggle 100 hosts
   - Delete 20 resources
   - Export/import cycles

2. **Performance** (5 tests)
   - 100 cert renewals
   - 500 host toggles
   - Large exports/imports

3. **Error Handling** (5 tests)
   - Mixed success/failure
   - Network failures
   - API rate limiting

### Coverage Targets
- Phase 4 modules: **>= 80%**
- Overall project: **>= 85%**
- Critical paths: **>= 90%**

---

## Performance Targets

| Metric | Target |
|--------|--------|
| Bulk operations | < 1s per item (avg) |
| Concurrent items | 10-50 simultaneously |
| Export 1000 resources | < 10 seconds |
| Import 1000 resources | < 30 seconds |
| Memory usage | < 200MB |

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| NPM API rate limiting | High | Rate limiting, exponential backoff |
| Concurrent failures | Medium | Error resilience, detailed reporting |
| Large imports | Medium | Stream processing, chunked imports |
| Cert renewal failures | High | Pre-validation, dry-run testing |

---

## Code Estimates

| Component | Production | Tests | Total |
|-----------|-----------|-------|-------|
| `tools/bulk.py` | 800 | 800 | 1,600 |
| `utils/filters.py` | 400 | 500 | 900 |
| `utils/batch.py` | 500 | 400 | 900 |
| `utils/config_transfer.py` | 600 | 400 | 1,000 |
| `models/bulk.py` | 300 | - | 300 |
| Integration tests | - | 1,100 | 1,100 |
| **Total** | **2,600** | **3,200** | **5,800** |

---

## Success Criteria

### Functional
- [ ] `npm_bulk_operations` tool registered and functional
- [ ] All 5 operations working (renew, toggle, delete, export, import)
- [ ] Concurrent processing with configurable batch_size
- [ ] Dry-run mode for all operations
- [ ] Advanced filtering (patterns, dates, expiration)
- [ ] Configuration export/import (JSON/YAML)
- [ ] Error handling with per-item results
- [ ] **28/28 tools (100% PRD)**

### Testing
- [ ] 105 unit tests passing
- [ ] 18 integration tests passing
- [ ] Coverage >= 80% (Phase 4)
- [ ] Coverage >= 85% (overall)
- [ ] No regressions (649 tests maintained)

### Quality
- [ ] All linters passing (`ruff`)
- [ ] All type checks passing (`mypy`)
- [ ] Complete docstrings (Google style)
- [ ] Logging integrated
- [ ] Security audit (credentials in export)

### Documentation
- [ ] Bulk operations tool documented
- [ ] Tool Catalog updated
- [ ] Performance benchmarks documented
- [ ] Export/import guide
- [ ] Advanced filtering examples

---

## PRD Completion

**Current**: 27/28 tools (96%)
**After Phase 4**: 28/28 tools (100%) ✅

**Phase Progress**:
- ✅ Phase 1: Foundation (0 tools, 88.32% coverage)
- ✅ Phase 2: Core Tools (15 tools, 85%+ coverage)
- ✅ Phase 3: Extended Features (12 tools, 86.44% coverage)
- 🔄 Phase 4: Bulk Operations (1 tool, planned)
- 📋 Phase 5: Testing & Documentation (planned)
- 📋 Phase 6: Release Preparation (planned)

---

## Next Steps

### Immediate (Session 22)
1. Implement Pydantic models for bulk operations
2. Build batch processor with asyncio.gather()
3. Implement renew_certificates operation
4. Implement toggle_hosts operation
5. Implement delete_resources operation
6. Write 35-40 unit tests

### Short Term (Session 23)
1. Implement configuration export (JSON/YAML)
2. Implement configuration import (merge/replace)
3. Build advanced filtering engine
4. Write integration tests
5. Performance testing

### Medium Term (Phase 5)
1. End-to-end integration testing
2. User documentation and guides
3. Example workflows
4. Performance benchmarks

---

## References

- **Planning Document**: `.claude/phases/phase_4.md`
- **Session Log**: `.claude/sessions/session_21.md`
- **PRD**: `docs/PRD.md` (Section 7.2.9, 10.4)
- **Phase 3 Completion**: `.claude/PHASE_3_COMPLETION.md`
- **Technical Debt**: `.claude/TECHNICAL_DEBT.md`

---

**Created**: 2025-10-27 (Session 21)
**Status**: 📋 READY FOR IMPLEMENTATION
**Next Session**: Session 22 - Bulk Operations Implementation
**Estimated Completion**: 2-3 sessions (~6-9 hours)
**PRD Completion**: 96% → 100%
