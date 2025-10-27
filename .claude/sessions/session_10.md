# Session 10: Phase 2 Planning and Architecture Design

**Date**: 2025-10-26
**Duration**: ~1.5 hours
**Status**: ✅ Complete
**Phase**: Phase 2 - Planning

## Session Objectives

1. ✅ Review PRD Phase 2 requirements (Section 10.3)
2. ✅ Review Tool Catalog for first 12-15 tools
3. ✅ Research MCP SDK architecture and best practices
4. ✅ Design MCP server architecture
5. ✅ Create comprehensive Phase 2 plan document
6. ✅ Define tool prioritization strategy
7. ✅ Create day-by-day implementation roadmap

## Work Completed

### 1. Requirements Analysis ✅

**PRD Phase 2 Review**:
- Target: Weeks 3-4 (5 sessions)
- Scope: MCP server + 12 core tools
- Updated scope: 15 tools (7 instance + 3 proxy + 3 cert + 2 access)
- Deliverables: Functional MCP server, 12+ tools, 70%+ coverage

**Tool Catalog Analysis**:
- Reviewed all 28 tools across 10 categories
- Identified first 15 tools for Phase 2:
  1. **Instance Management**: 7 tools (expanded from 4 in PRD v1.0)
     - npm_manage_instance
     - npm_get_instance
     - npm_list_instances
     - npm_select_instance
     - npm_update_instance_credentials
     - npm_validate_instance_config
     - npm_set_default_instance
  2. **Proxy Hosts**: 3 tools
     - npm_manage_proxy_host
     - npm_list_proxy_hosts
     - npm_get_proxy_host
  3. **Certificates**: 3 tools
     - npm_manage_certificate
     - npm_list_certificates
     - npm_validate_certificate
  4. **Access Lists**: 2 tools
     - npm_manage_access_list
     - npm_list_access_lists

### 2. MCP SDK Research ✅

**Key Findings from SDK Documentation**:

1. **FastMCP Framework** (recommended approach):
   - Decorator-based tool registration (@mcp.tool())
   - Automatic parameter extraction from type hints
   - Automatic JSON schema generation
   - Built-in lifespan management
   - Minimal boilerplate

2. **Lifespan Pattern**:
   ```python
   @asynccontextmanager
   async def server_lifespan(server: FastMCP) -> AsyncIterator[ServerContext]:
       # Startup: initialize Phase 1 components
       yield context
       # Shutdown: cleanup resources
   ```

3. **Context Injection**:
   - Tools receive `Context[ServerSession, ServerContext]` parameter
   - Auto-injected by FastMCP (not passed by caller)
   - Access lifespan context via `ctx.request_context.lifespan_context`

4. **Tool Patterns**:
   - Use type hints for automatic validation
   - Return Pydantic models for structured output
   - Use `ctx.info()` and `ctx.report_progress()` for logging

### 3. Architecture Design ✅

**Designed 4-Layer Architecture**:

```
┌─────────────────────────────────────┐
│      LLM Client (Claude, etc.)      │
└────────────────┬────────────────────┘
                 │ MCP Protocol
┌────────────────▼────────────────────┐
│         MCP Server Layer            │
│  • FastMCP Server                   │
│  • Tool Registration                │
│  • Lifespan Management              │
└────────────────┬────────────────────┘
                 │
┌────────────────▼────────────────────┐
│       Tool Implementation Layer     │
│  • 15 Tool Functions                │
│  • BaseTool Helpers                 │
│  • Instance Manager                 │
└────────────────┬────────────────────┘
                 │
┌────────────────▼────────────────────┐
│      Phase 1 Foundation Layer       │
│  • Config, Auth, Client, Models     │
└────────────────┬────────────────────┘
                 │
┌────────────────▼────────────────────┐
│      NPM Instance(s) API            │
└─────────────────────────────────────┘
```

**Key Components**:

1. **server.py**: FastMCP server with async lifespan
2. **ServerContext**: Shared context with Phase 1 components
3. **InstanceManager**: Multi-instance connection pooling
4. **BaseTool**: Common helpers for all tools
5. **Tool modules**: instance.py, proxy_host.py, certificate.py, access_list.py

### 4. Phase 2 Plan Document ✅

**Created**: `.claude/phases/phase_2.md` (10,500+ words)

**Document Structure**:
- Overview and status
- Prerequisites
- Technical specifications (architecture, components)
- Implementation checklist (day-by-day breakdown)
- Testing requirements (unit + integration)
- Success criteria
- Deliverables
- Blockers and risks
- Architecture decisions (4 major decisions documented)
- Tool prioritization strategy
- References

**Day-by-Day Breakdown** (5 Sessions):

- **Session 11** (Day 1-2): MCP Server Core
  - FastMCP server setup
  - ServerContext implementation
  - Lifespan management
  - Phase 1 integration
  - ~25 tests

- **Session 12** (Day 3-4): Instance Manager
  - Multi-instance management
  - Connection pooling
  - Instance selection
  - ~35 tests

- **Session 13** (Day 5-6): Instance Management Tools
  - 7 instance tools
  - BaseTool helpers
  - ~50 tests

- **Session 14** (Day 7-8): Proxy Host Tools
  - 3 proxy host tools
  - Complex parameter handling
  - ~35 tests

- **Session 15** (Day 9-10): Certificate + Access List Tools
  - 3 certificate tools
  - 2 access list tools
  - Integration testing
  - ~50 tests

**Total Estimated**:
- Production code: 1500-2000 LOC
- Test code: 2500-3000 LOC
- Tests: 230+ tests
- Coverage target: 70%+ overall, 80%+ critical

### 5. Architecture Decisions Documented ✅

**Decision 1: FastMCP vs. Low-Level SDK**
- **Chosen**: FastMCP Framework
- **Rationale**: Faster development, type safety, minimal boilerplate
- **Trade-off**: Less fine-grained control

**Decision 2: Shared Context vs. Global State**
- **Chosen**: Shared Context via Lifespan
- **Rationale**: FastMCP pattern, proper lifecycle, testable
- **Trade-off**: Slightly more complex context passing

**Decision 3: Tool Count (15 vs. 12)**
- **Chosen**: Implement 15 tools
- **Rationale**: Instance tools expanded to 7, access lists simple additions
- **Impact**: Slightly more work but better coverage

**Decision 4: Parameter Validation**
- **Chosen**: Hybrid (Type Hints + Pydantic)
- **Rationale**: Simple params use type hints, complex use Pydantic models
- **Trade-off**: Some duplication

### 6. Tool Prioritization Strategy ✅

**Order Rationale**:
1. Server infrastructure first (foundation)
2. Instance manager second (required by all tools)
3. Instance tools third (enables multi-instance)
4. Proxy host tools fourth (most-used NPM feature)
5. Certificate + Access tools last (complement proxy hosts)

**Within-Category Priority**:
- Simple listing tools first (demonstrate patterns)
- Complex management tools last (build on patterns)
- Validation tools after creation tools

## Technical Decisions

### Integration with Phase 1

**Lifespan Integration**:
```python
async def server_lifespan(server: FastMCP) -> AsyncIterator[ServerContext]:
    # Initialize Phase 1 components
    config = await load_config()  # Phase 1 loader
    auth_manager = AuthManager(config)  # Phase 1 auth
    instance_manager = InstanceManager(config, auth_manager)
    logger = setup_logging()  # Phase 1 logging

    # Pre-authenticate default instance
    await auth_manager.get_valid_token(default_instance)

    yield ServerContext(config, auth_manager, instance_manager, logger)

    # Cleanup
    await instance_manager.cleanup()
    await auth_manager.cleanup()
```

**Tool Pattern**:
```python
@mcp.tool()
async def npm_manage_proxy_host(
    operation: Literal["create", "update", "delete"],
    ctx: Context[ServerSession, ServerContext],
    instance_name: Optional[str] = None,
    # ... parameters
) -> Dict[str, Any]:
    # Get server context
    server_ctx = ctx.request_context.lifespan_context

    # Get NPM client
    client = await server_ctx.instance_manager.get_client(instance_name)

    # Call Phase 1 NPM client
    result = await client.post("/api/nginx/proxy-hosts", json=data)

    # Parse with Phase 1 Pydantic model
    proxy_host = ProxyHost(**result)

    return {"success": True, "proxy_host": proxy_host.model_dump()}
```

### Testing Strategy

**Unit Testing**:
- Mock `Context[ServerSession, ServerContext]` for tool tests
- Mock NPM API responses with `httpx.MockTransport`
- Test Phase 1 components in isolation
- Test InstanceManager with mocked clients

**Integration Testing**:
- Real server startup with Phase 1 components
- End-to-end tool execution via MCP protocol
- Mock NPM API server for realistic responses
- Multi-instance workflows

**Fixtures**:
```python
@pytest.fixture
def server_context():
    """ServerContext with mocked Phase 1 components"""
    return ServerContext(mock_config, mock_auth, instance_manager, logger)

@pytest.fixture
def mcp_context(server_context):
    """MCP Context for tool tests"""
    # Mock Context with server_context as lifespan_context
```

## Risks Identified and Mitigations

### Risk 1: MCP SDK API Changes
- **Impact**: Medium
- **Mitigation**: Pin SDK version, test with specific version

### Risk 2: FastMCP Context Injection Complexity
- **Impact**: Medium
- **Mitigation**: Study SDK examples, create helper functions

### Risk 3: Tool Parameter Complexity
- **Impact**: Low
- **Mitigation**: Use Pydantic models, clear docstrings

### Risk 4: Multi-Instance State Management
- **Impact**: Medium
- **Mitigation**: Thread-safe design, comprehensive tests

### Risk 5: Claude Desktop Integration
- **Impact**: High
- **Mitigation**: Follow MCP spec exactly, test with real client

## Files Created

### Documentation
- `.claude/phases/phase_2.md` - Complete Phase 2 plan (10,500 words)
- `.claude/sessions/session_10.md` - This session summary

### Total Output
- Planning documents: ~13,000 words
- Architecture diagrams: 2 diagrams (ASCII art)
- Implementation roadmap: 5 sessions planned
- Code examples: 10+ code snippets

## Metrics

### Planning Coverage
- ✅ All Phase 2 requirements analyzed
- ✅ All 15 tools specified
- ✅ MCP SDK patterns researched
- ✅ Architecture designed
- ✅ Implementation plan created
- ✅ Testing strategy defined
- ✅ Risks identified and mitigated

### Documentation Quality
- Comprehensive overview (prerequisites, objectives, deliverables)
- Detailed technical specifications
- Day-by-day implementation checklist
- Architecture decisions with rationale
- Testing requirements (210+ unit tests, 20+ integration tests)
- Success criteria (functional, testing, quality, docs, performance)
- Blockers and risks section
- Complete references

## Next Session (Session 11): MCP Server Core Implementation

### Objectives
1. Create FastMCP server (`server.py`)
2. Implement ServerContext class
3. Implement async lifespan function
4. Integrate Phase 1 components
5. Create entry point (`__main__.py`)
6. Write 20-25 server tests
7. Achieve 85%+ coverage for server module

### Prerequisites
- Phase 2 plan reviewed and understood
- MCP SDK 1.19.0+ installed
- Python 3.13 venv activated
- Phase 1 components working (verified Session 9)

### Deliverables
- Functional MCP server that starts/stops
- Phase 1 integration complete
- Server tests passing
- Documentation updated

## Key Learnings

1. **FastMCP is the Right Choice**: Decorator-based approach will significantly reduce boilerplate compared to low-level SDK

2. **Lifespan Pattern is Powerful**: Async context managers provide clean startup/shutdown with Phase 1 integration

3. **15 Tools is Manageable**: Instance management expansion is justified, access lists are simple additions

4. **Testing is Critical**: 230+ tests needed to maintain quality, but following TDD will make this achievable

5. **Phase 1 Integration is Straightforward**: Existing components (config, auth, client, models) integrate cleanly via ServerContext

## Planning Completeness Assessment

✅ **Complete Planning Achieved**:
- [x] Requirements analyzed (PRD + Tool Catalog)
- [x] Architecture designed (4-layer with component breakdown)
- [x] Implementation roadmap created (5 sessions, day-by-day)
- [x] Testing strategy defined (unit + integration)
- [x] Success criteria established (functional, quality, coverage)
- [x] Risks identified and mitigations planned
- [x] Architecture decisions documented with rationale
- [x] Tool prioritization strategy defined
- [x] Integration approach specified (Phase 1 components)
- [x] Documentation requirements listed

**Ready to Begin Implementation**: ✅ Yes

---

**Session Status**: ✅ **COMPLETE**
**Phase 2 Status**: 🔄 Ready to Start
**Next Session**: Session 11 (MCP Server Core)
**Blocking Issues**: None
