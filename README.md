# Yggdrasil MCP Server

Git hosting integration MCP server for connecting GitHub and GitLab with your AI assistant.

Named after Yggdrasil, the world tree in Norse mythology that connects all the nine realms. Just as Yggdrasil connects different worlds, this server connects different Git hosting platforms.

## Features

### GitLab Integration
- List issues across projects
- Create and update issues
- Manage merge requests
- Query project information
- Link issues to Planify tasks

### GitHub Integration (Coming Soon)
- List issues across repositories
- Create and update issues
- Manage pull requests
- Query repository information

## Requirements

- Python 3.9+
- GitLab CLI (`glab`) installed and authenticated
- GitHub CLI (`gh`) installed and authenticated (for GitHub features)

## Installation

```bash
# Install glab
# Fedora/RHEL
sudo dnf install glab

# Ubuntu/Debian
sudo apt install glab

# Authenticate with GitLab
glab auth login

# Install Yggdrasil
cd yggdrasil-mcp-server
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Configuration

Add to your Hugin `config.toml`:

```toml
[servers.yggdrasil]
command = "/var/home/sri/Projects/yggdrasil-mcp-server/.venv/bin/python"
args = ["-m", "yggdrasil_mcp_server.server"]
```

## Usage

Via Hugin:

```
"Show me my open GitLab issues"
"Create a GitLab issue in myproject: Add new feature"
"List merge requests waiting for my review"
"Link GitLab issue #42 to my Planify task 'Implement feature'"
```

## Tools Provided

### GitLab
- `list_gitlab_issues` - List issues with filtering
- `get_gitlab_issue` - Get detailed issue information
- `create_gitlab_issue` - Create new issue
- `update_gitlab_issue` - Update existing issue
- `list_gitlab_mrs` - List merge requests
- `list_gitlab_projects` - List your projects

### Cross-Platform
- `link_issue_to_task` - Link Git issue to Planify task (stored in Muninn)

## Development

```bash
# Run tests
pytest tests/

# Test GitLab connection
glab issue list
```

## Architecture

```
Yggdrasil MCP Server
├── GitLab Provider (wraps glab CLI)
├── GitHub Provider (wraps gh CLI)
└── Cross-platform utilities
```

## License

MIT
