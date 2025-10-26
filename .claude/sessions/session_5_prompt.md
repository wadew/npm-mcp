# Session 5 Startup Prompt

**Copy and paste this prompt to start Session 5:**

---

Begin Phase 1, Day 6-7 (Session 5) - Authentication Manager Part 2 (GREEN Phase) following strict TDD methodology as outlined in .claude/CLAUDE.md and .claude/phases/phase_1.md.

**Context from Session 4:**
- Session 4 completed TokenCache implementation (23 tests passing, 89.89% coverage)
- Session 4 wrote 9 integration tests for AuthManager (currently in RED phase - properly failing)
- Total: 61 auth tests (52 passing, 9 failing as expected)

**Session 5 Tasks - GREEN Phase Implementation:**

1. **Integrate TokenCache with AuthManager** (`src/npm_mcp/auth/manager.py`):
   - Add optional `token_cache: TokenCache | None` parameter to `__init__`
   - Load tokens from disk cache on initialization (if token_cache provided)
   - Save tokens to disk cache in `authenticate()` method
   - Update `get_valid_token()` to check disk cache before memory cache
   - Implement `get_valid_token_with_refresh()` for proactive token refresh

2. **Expected Code Changes**:
   - File: `src/npm_mcp/auth/manager.py`
   - Estimated: ~50-75 lines of code changes/additions
   - New method: `get_valid_token_with_refresh(instance_name, buffer_minutes=5)`
   - Modified methods: `__init__`, `authenticate`, `get_valid_token`

3. **Testing Goals**:
   - All 61 tests passing (29 Session 3 + 23 TokenCache + 9 integration)
   - Auth module coverage: maintain 90%+ (currently 93.66%)
   - Overall project coverage: maintain 80%+

4. **Quality Gates**:
   - Run: `pytest tests/unit/test_auth/ -v` (all 61 tests must pass)
   - Run: `ruff check src/npm_mcp/auth/` (must pass)
   - Run: `mypy src/npm_mcp/auth/` (must pass)
   - Run: `pytest --cov=src/npm_mcp/auth --cov-report=term-missing` (90%+ coverage)

5. **After GREEN Phase Complete**:
   - Run REFACTOR phase (ruff, mypy fixes)
   - Run full test suite with coverage
   - Update session 5 documentation
   - Commit all changes with conventional commit message
   - Update phase 1 progress tracker

**Files to Review First**:
1. `.claude/sessions/session_4.md` - Complete session 4 summary
2. `.claude/phases/phase_1.md` - Current phase status
3. `src/npm_mcp/auth/token_cache.py` - TokenCache implementation to integrate
4. `src/npm_mcp/auth/manager.py` - AuthManager to modify
5. `tests/unit/test_auth/test_manager.py` - Integration tests to pass (lines 650-1050)

**Key Decision from Session 4**:
- TokenCache is optional - AuthManager must work with AND without it
- When token_cache provided: check disk cache → memory cache → authenticate
- When token_cache not provided: memory cache only (backward compatible)
- Proactive refresh uses `is_token_expiring_soon()` with configurable buffer

**Success Criteria**:
- ✅ All 61 auth tests passing
- ✅ Auth module coverage >= 90%
- ✅ All quality checks passing (ruff, mypy)
- ✅ No regressions in existing functionality
- ✅ Session 5 documented
- ✅ Changes committed to git

Follow strict TDD GREEN → REFACTOR cycle. Start by reading Session 4 summary for complete context.

---

**Quick Start Commands:**
```bash
# Verify environment
source venv/bin/activate
pytest tests/unit/test_auth/ --collect-only  # Should show 61 tests

# Check current status
pytest tests/unit/test_auth/test_manager.py::TestDiskTokenCaching -v  # Should show failures
pytest tests/unit/test_auth/test_token_cache.py -v  # Should all pass

# After implementation
pytest tests/unit/test_auth/ -v --cov=src/npm_mcp/auth --cov-report=term-missing
ruff check src/npm_mcp/auth/
mypy src/npm_mcp/auth/
```
