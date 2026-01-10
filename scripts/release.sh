#!/bin/bash
# Release script for npm-mcp
# Usage: ./scripts/release.sh <version>
# Example: ./scripts/release.sh 1.0.0

set -e

VERSION=$1

if [ -z "$VERSION" ]; then
    echo "Usage: $0 <version>"
    echo "Example: $0 1.0.0"
    exit 1
fi

# Validate version format
if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-rc[0-9]+)?$ ]]; then
    echo "Error: Invalid version format. Use semantic versioning (e.g., 1.0.0 or 1.0.0-rc1)"
    exit 1
fi

echo "Preparing release v$VERSION..."

# Ensure we're on the main branch
BRANCH=$(git rev-parse --abbrev-ref HEAD)
if [ "$BRANCH" != "main" ]; then
    echo "Warning: Not on main branch (currently on $BRANCH)"
    read -p "Continue anyway? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Ensure working directory is clean
if ! git diff-index --quiet HEAD --; then
    echo "Error: Working directory has uncommitted changes"
    echo "Please commit or stash your changes first"
    exit 1
fi

# Update version in pyproject.toml
echo "Updating version in pyproject.toml..."
sed -i '' "s/^version = .*/version = \"$VERSION\"/" pyproject.toml

# Verify the change
grep "^version = " pyproject.toml

# Run tests before release
echo "Running tests..."
uv run pytest --cov=src/npm_mcp --cov-fail-under=80

# Run linting
echo "Running linting..."
uv run ruff check .
uv run ruff format --check .

# Build and validate package
echo "Building package..."
python -m build
twine check dist/*

# Commit version bump
echo "Committing version bump..."
git add pyproject.toml
git commit -m "chore: bump version to $VERSION"

# Create tag
echo "Creating tag v$VERSION..."
git tag "v$VERSION"

echo ""
echo "=========================================="
echo "Release v$VERSION prepared successfully!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Review the changes: git log -1 && git show v$VERSION"
echo "  2. Push to trigger CI/CD: git push origin main --tags"
echo "  3. Monitor GitLab pipeline for PyPI publishing"
echo "  4. (Optional) Mirror to GitHub: git push github main --tags"
echo ""
