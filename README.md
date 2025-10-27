# Nginx Proxy Manager MCP Server

A comprehensive Model Context Protocol (MCP) server that enables Large Language Models to manage Nginx Proxy Manager instances through natural language interactions.

> **Status**: Phase 2 Complete - 15 Core Tools Implemented & Tested ✅

## Quick Links

- [📋 Product Requirements Document](./docs/PRD.md)
- [🔧 Tool Catalog](./docs/TOOL_CATALOG.md)
- [⚙️ Configuration Example](./docs/instances.example.yaml)
- [📚 Full Documentation](./docs/README.md)
- [🔬 Research Summary](./docs/RESEARCH_SUMMARY.md)
- [🧪 Test Coverage Report](./coverage.json) - 86.44% overall coverage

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

- **15 Core Tools Implemented**: Instance management, proxy hosts, certificates, and access lists
- **Multi-Instance Management**: Manage unlimited NPM instances with secure credential handling
- **Production-Ready**: JWT authentication, retry logic, connection pooling, comprehensive logging
- **MCP Best Practices**: Following 2025 industry standards for LLM-tool integration
- **Type Safety**: Pydantic validation for all operations
- **Test-Driven Development**: 86.44% code coverage with 535+ passing tests

## Project Status

**Current Phase**: Phase 2 Complete ✅ - Ready for Phase 3

### Completed Phases

**Phase 1: Foundation** ✅ (Sessions 1-10)
- ✅ Configuration system (YAML, env vars, encryption) - 96.05% coverage
- ✅ Authentication manager with JWT token caching - 82.93% coverage
- ✅ HTTP client with retry logic - 71.52% coverage
- ✅ NPM client with auth injection - 75.74% coverage
- ✅ All Pydantic models for NPM resources - 90%+ coverage
- ✅ InstanceManager for connection pooling - 93.25% coverage
- ✅ Structured logging with structlog - 96.49% coverage

**Phase 2: MCP Server & Core Tools** ✅ (Sessions 11-15)
- ✅ FastMCP server with lifespan management - 100% coverage
- ✅ Instance management tools (7 tools) - 79.58% coverage
- ✅ Proxy host management tools (3 tools) - 83.46% coverage
- ✅ Certificate management tools (3 tools) - 84.65% coverage
- ✅ Access list management tools (2 tools) - 95.96% coverage
- ✅ **Total: 15 functional MCP tools**
- ✅ Overall project coverage: **86.44%**

### Next Steps
- 🔄 Phase 3: Extended Tools (Weeks 5-6)
  - Stream management (2 tools)
  - Redirection & dead hosts (2 tools)
  - User management (2 tools)
  - System & reporting (4 tools)
- ⏳ Phase 4: Advanced Features (Weeks 7-8)
- ⏳ Phase 5: Release Preparation (Weeks 9-10)

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://gitlab.prod.thezephyrco.com/mcps/npm_mcp.git
cd npm_mcp

# Install dependencies using uv (recommended)
uv sync

# Or using pip
pip install -e .
```

### Configuration

Create your NPM instance configuration:

```bash
mkdir -p ~/.npm-mcp
cp docs/instances.example.yaml ~/.npm-mcp/instances.yaml
```

Edit `~/.npm-mcp/instances.yaml` with your NPM credentials:

```yaml
instances:
  - name: production
    host: npm.example.com
    port: 81
    use_https: true
    username: admin
    password: ${NPM_PASSWORD}  # Or use environment variable
    default: true

settings:
  timeout: 30
  retry_attempts: 3
  log_level: INFO
```

### Running the Server

```bash
# Run directly
python -m npm_mcp

# Or if installed via pip
npm-mcp
```

### Integration with Claude Desktop

Add to your Claude Desktop MCP settings (`~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "npm-mcp": {
      "command": "uv",
      "args": ["run", "npm-mcp"],
      "cwd": "/path/to/npm_mcp"
    }
  }
}
```

## Available Tools (Phase 2)

The server currently provides 15 MCP tools across 4 categories:

### Instance Management (7 tools)

- **npm_manage_instance**: Create, update, delete, or test NPM instances
- **npm_get_instance**: Get detailed information about an instance
- **npm_list_instances**: List all configured instances with filtering
- **npm_select_instance**: Set the active instance for operations
- **npm_update_instance_credentials**: Update credentials for an instance
- **npm_validate_instance_config**: Pre-flight validation for instance configuration
- **npm_set_default_instance**: Change the default instance

### Proxy Host Management (3 tools)

- **npm_manage_proxy_host**: Create, update, delete, enable, or disable proxy hosts
- **npm_list_proxy_hosts**: List all proxy hosts with filtering
- **npm_get_proxy_host**: Get detailed proxy host information

### Certificate Management (3 tools)

- **npm_list_certificates**: List SSL/TLS certificates with expiration tracking
- **npm_manage_certificate**: Create, update, delete, or renew certificates
  - Supports Let's Encrypt (HTTP and DNS challenges)
  - Supports custom certificate uploads
- **npm_validate_certificate**: Pre-flight validation for certificate configuration

### Access List Management (2 tools)

- **npm_list_access_lists**: List IP-based access control lists
- **npm_manage_access_list**: Create, update, or delete access lists
  - IP-based access control (IPv4/IPv6 with CIDR notation)
  - HTTP Basic Authentication support

## Tool Usage Examples

### Managing Proxy Hosts

```python
# Example: Create a proxy host with SSL certificate
# Using natural language with Claude:

"Create a proxy host for example.com pointing to localhost:3000
with Let's Encrypt SSL and force HTTPS"

# The MCP server will:
# 1. Create the proxy host
# 2. Configure SSL with Let's Encrypt
# 3. Enable force SSL option
# 4. Return the created configuration
```

### Certificate Management

```python
# Example: List expiring certificates
"Show me all SSL certificates expiring in the next 30 days"

# Example: Create wildcard certificate
"Create a wildcard certificate for *.example.com using
Cloudflare DNS challenge"
```

### Access Control

```python
# Example: Create IP-based access list
"Create an access list called 'Office Network' that allows
192.168.1.0/24 and requires HTTP basic auth with username 'admin'"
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
