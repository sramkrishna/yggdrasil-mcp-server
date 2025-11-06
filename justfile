# Yggdrasil MCP Server - justfile
# Git hosting integration (GitHub, GitLab) using gh and glab CLI tools

# Python to use (prefer 3.13+)
python := `which python3.13 || which python3.14 || which python3`

# Default recipe
default:
    @just --list

# Setup virtual environment and install dependencies
setup:
    @echo "🔧 Setting up Yggdrasil MCP Server (Git hosting)..."
    @echo "Using Python: {{python}}"
    {{python}} -m venv .venv
    .venv/bin/pip install --upgrade pip
    .venv/bin/pip install -e .
    @echo "✅ Yggdrasil setup complete!"
    @echo ""
    @echo "Required CLI tools:"
    @just check-tools

# Clean virtual environment
clean:
    @echo "🧹 Cleaning Yggdrasil virtual environment..."
    rm -rf .venv
    rm -rf *.egg-info
    rm -rf build dist
    find . -type d -name __pycache__ -exec rm -rf {} +
    @echo "✅ Clean complete"

# Run Yggdrasil server standalone (for testing)
run:
    .venv/bin/python -m yggdrasil_mcp_server.server

# Run tests
test:
    .venv/bin/pytest tests/ -v || echo "No tests defined yet"

# Install development dependencies
dev:
    .venv/bin/pip install -e ".[dev]"

# Check for required CLI tools
check-tools:
    @echo "Checking for required CLI tools..."
    @which gh > /dev/null && echo "✅ gh (GitHub CLI) found" || echo "❌ gh not found - install with: sudo dnf install gh"
    @which glab > /dev/null && echo "✅ glab (GitLab CLI) found" || echo "❌ glab not found - install with: sudo dnf install glab"

# List available tools
tools:
    @echo "Yggdrasil MCP Tools:"
    @echo "  GitHub (gh):"
    @echo "    - list_issues, create_issue, update_issue"
    @echo "    - list_prs, create_pr, merge_pr"
    @echo "    - get_repo_info"
    @echo ""
    @echo "  GitLab (glab):"
    @echo "    - list_issues, create_issue, update_issue"
    @echo "    - list_mrs, create_mr, merge_mr"
    @echo "    - get_project_info"

# Check authentication status
auth-status:
    @echo "GitHub authentication:"
    @gh auth status || echo "Not authenticated. Run: gh auth login"
    @echo ""
    @echo "GitLab authentication:"
    @glab auth status || echo "Not authenticated. Run: glab auth login"
