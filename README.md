# Nginx Proxy Manager MCP Server

A comprehensive Model Context Protocol (MCP) server that enables Large Language Models to manage Nginx Proxy Manager instances through natural language interactions.

> **Status**: Documentation Complete - Ready for Implementation

## Quick Links

- [📋 Product Requirements Document](./docs/PRD.md)
- [🔧 Tool Catalog](./docs/TOOL_CATALOG.md)
- [⚙️ Configuration Example](./docs/instances.example.yaml)
- [📚 Full Documentation](./docs/README.md)
- [🔬 Research Summary](./docs/RESEARCH_SUMMARY.md)

## Overview

This MCP server provides full-featured access to Nginx Proxy Manager's API, allowing AI assistants like Claude to:

- ✅ Configure reverse proxy hosts with SSL termination
- ✅ Manage SSL certificates (Let's Encrypt and custom)
- ✅ Control access lists and authentication
- ✅ Set up TCP/UDP stream forwarding
- ✅ Manage URL redirections and dead hosts
- ✅ Administer users and system settings
- ✅ Handle multiple NPM instances simultaneously

## Key Features

- **Full API Coverage**: 100% of NPM endpoints supported through 28 semantic tools
- **Multi-Instance Management**: Manage unlimited NPM instances with secure credential handling
- **Production-Ready**: JWT authentication, retry logic, connection pooling, comprehensive logging
- **MCP Best Practices**: Following 2025 industry standards for LLM-tool integration
- **Type Safety**: Pydantic validation for all operations

## Project Status

**Current Phase**: Research & Planning Complete ✅

### Completed
- ✅ Comprehensive NPM API analysis (50+ endpoints)
- ✅ MCP tool design (28 semantic tools with full instance CRUD)
- ✅ Multi-instance architecture design
- ✅ Security and authentication strategy
- ✅ Complete documentation suite (200+ pages)

### Next Steps
- 🔄 Implementation Phase 1: Foundation (Weeks 1-2)
- ⏳ Implementation Phase 2: Core Tools (Weeks 3-4)
- ⏳ Implementation Phase 3: Extended Features (Weeks 5-6)
- ⏳ Implementation Phase 4: Advanced Features (Weeks 7-8)
- ⏳ Implementation Phase 5: Release (Weeks 9-10)

## Quick Start (Future)

```bash
# Installation (when implemented)
pip install npm-mcp

# Configuration
mkdir -p ~/.npm-mcp
cp docs/instances.example.yaml ~/.npm-mcp/instances.yaml
# Edit instances.yaml with your NPM credentials

# Run
npm-mcp
```

## Documentation

All documentation is available in the [`docs/`](./docs/) directory:

- **[PRD.md](./docs/PRD.md)** (67 pages): Complete product requirements, API analysis, architecture, and roadmap
- **[TOOL_CATALOG.md](./docs/TOOL_CATALOG.md)** (50 pages): All 25 tools with full specifications and examples
- **[README.md](./docs/README.md)**: User-facing documentation with examples
- **[RESEARCH_SUMMARY.md](./docs/RESEARCH_SUMMARY.md)** (45 pages): Research findings and key decisions
- **[instances.example.yaml](./docs/instances.example.yaml)**: Configuration template with all options

## Architecture

```
┌─────────────────────────────────────┐
│         LLM Client (Claude)         │
└─────────────┬───────────────────────┘
              │ MCP Protocol
┌─────────────▼───────────────────────┐
│       MCP Server (Python)           │
│  • 25 Semantic Tools                │
│  • Multi-Instance Manager           │
│  • JWT Authentication               │
│  • Pydantic Validation              │
└─────────────┬───────────────────────┘
              │ HTTP/REST
┌─────────────▼───────────────────────┐
│    NPM Instance(s) API (Port 81)    │
└─────────────────────────────────────┘
```

## Technology Stack

- **Python**: >= 3.11
- **MCP SDK**: >= 1.19.0
- **httpx**: >= 0.28.0 (Async HTTP client)
- **Pydantic**: >= 2.12.0 (Validation)
- **PyYAML**: >= 6.0.3 (Configuration)
- **Cryptography**: >= 46.0.0 (Security)

## Development

```bash
# Clone repository
git clone https://gitlab.prod.thezephyrco.com/mcps/npm_mcp.git
cd npm_mcp

# Setup (future)
pip install -e ".[dev]"

# Run tests (future)
pytest
```

## Contributing

This project is in the planning phase. Implementation contributions will be welcome once the foundation is complete.

## License

MIT License - See [LICENSE](./LICENSE) file for details

## Acknowledgments

- [Nginx Proxy Manager](https://nginxproxymanager.com/) - The excellent reverse proxy manager
- [Anthropic MCP](https://modelcontextprotocol.io/) - The Model Context Protocol
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) - Official Python implementation

---

**Last Updated**: 2025-10-26
**Version**: 0.1.0-alpha (Documentation Phase)
**Maintainer**: Wade Woolwine <wade.woolwine@gmail.com>
