# Multi-stage Dockerfile for NPM MCP Server
# Target: Production-ready image < 200MB

# ==============================================================================
# Stage 1: Builder - Install dependencies and compile bytecode
# ==============================================================================
FROM python:3.11-slim AS builder

# Set working directory
WORKDIR /build

# Install system dependencies for building Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency resolution (match local version)
RUN pip install --no-cache-dir uv==0.8.22

# Copy project files (needed for installation)
COPY pyproject.toml ./
COPY src/ src/

# Create virtual environment and install package with dependencies
# Using uv pip install instead of uv sync for better Docker compatibility
RUN uv venv && \
    . .venv/bin/activate && \
    uv pip install .

# Compile Python bytecode for faster startup
RUN python -m compileall -b src/

# ==============================================================================
# Stage 2: Runtime - Minimal production image
# ==============================================================================
FROM python:3.11-slim

# Metadata
LABEL maintainer="Wade Woolwine <wade.woolwine@gmail.com>"
LABEL description="Nginx Proxy Manager MCP Server - AI-powered NPM management"
LABEL version="1.0.0-rc1"
LABEL org.opencontainers.image.source="https://gitlab.prod.thezephyrco.com/mcps/npm_mcp"
LABEL org.opencontainers.image.licenses="MIT"

# Set working directory
WORKDIR /app

# Create non-root user for security
# UID 1000 is standard for non-root users
RUN useradd -m -u 1000 -s /bin/bash npm-mcp && \
    chown -R npm-mcp:npm-mcp /app

# Copy virtual environment from builder
COPY --from=builder --chown=npm-mcp:npm-mcp /build/.venv /app/.venv

# Copy source code from builder (with compiled bytecode)
COPY --from=builder --chown=npm-mcp:npm-mcp /build/src /app/src

# Set up environment variables
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH="/app/src:$PYTHONPATH"

# Switch to non-root user
USER npm-mcp

# Health check - verify the module loads correctly
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import npm_mcp; print('healthy')" || exit 1

# Expose MCP stdio interface (no network ports needed)
# MCP servers typically run via stdio, not HTTP

# Default command - run the MCP server
CMD ["python", "-m", "npm_mcp"]

# ==============================================================================
# Usage:
#
# Build:
#   docker build -t npm-mcp-server:latest .
#
# Run with Claude Desktop (stdio mode):
#   docker run -i npm-mcp-server:latest
#
# Run with configuration volume:
#   docker run -i \
#     -v ~/npm-mcp-config:/config \
#     -e NPM_MCP_CONFIG=/config/instances.yaml \
#     npm-mcp-server:latest
#
# Check image size:
#   docker images npm-mcp-server:latest --format "{{.Size}}"
#
# ==============================================================================
