"""Main MCP server implementation for Yggdrasil Git hosting integration."""

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict

# Add src directory to Python path for imports
src_dir = Path(__file__).parent.parent
sys.path.insert(0, str(src_dir))

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.lowlevel.server import NotificationOptions
import mcp.server.stdio
import mcp.types as types

from yggdrasil_mcp_server.providers.gitlab import GitLabProvider

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("yggdrasil_mcp_server")

# Initialize providers
gitlab_provider = GitLabProvider()

server = Server("yggdrasil-mcp-server")


@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """List available Git hosting tools."""
    tools = []

    # GitLab tools
    if gitlab_provider.available:
        # Read-only GitLab tools (always available)
        gitlab_read_tools = [
            types.Tool(
                name="list_gitlab_issues",
                description="List GitLab issues with filtering options. Can filter by project, assignee, state, and labels.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "project": {
                            "type": "string",
                            "description": "Project path (e.g., 'group/project'). If not specified, lists issues from all accessible projects.",
                        },
                        "assignee": {
                            "type": "string",
                            "description": "Filter by assignee username. Use '@me' for issues assigned to you.",
                        },
                        "state": {
                            "type": "string",
                            "enum": ["opened", "closed", "all"],
                            "description": "Issue state (default: 'opened')",
                        },
                        "labels": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Filter by labels",
                        },
                        "limit": {
                            "type": "number",
                            "description": "Maximum number of issues to return (default: 20)",
                        },
                    },
                    "required": [],
                },
            ),
            types.Tool(
                name="get_gitlab_issue",
                description="Get detailed information about a specific GitLab issue",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "issue_id": {
                            "type": "string",
                            "description": "Issue ID or IID",
                        },
                        "project": {
                            "type": "string",
                            "description": "Project path (required if using IID)",
                        },
                    },
                    "required": ["issue_id"],
                },
            ),
        ]

        # Write tools (only available if not in READ_ONLY mode)
        gitlab_write_tools = [
            types.Tool(
                name="create_gitlab_issue",
                description="Create a new GitLab issue (DISABLED in read-only mode)",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "title": {
                            "type": "string",
                            "description": "Issue title",
                        },
                        "project": {
                            "type": "string",
                            "description": "Project path (e.g., 'group/project')",
                        },
                        "description": {
                            "type": "string",
                            "description": "Issue description (markdown supported)",
                        },
                        "assignee": {
                            "type": "string",
                            "description": "Assign to user (username)",
                        },
                        "labels": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Issue labels",
                        },
                        "milestone": {
                            "type": "string",
                            "description": "Milestone title",
                        },
                    },
                    "required": ["title", "project"],
                },
            ),
            types.Tool(
                name="update_gitlab_issue",
                description="Update an existing GitLab issue",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "issue_id": {
                            "type": "string",
                            "description": "Issue ID or IID",
                        },
                        "project": {
                            "type": "string",
                            "description": "Project path",
                        },
                        "title": {
                            "type": "string",
                            "description": "New title",
                        },
                        "description": {
                            "type": "string",
                            "description": "New description",
                        },
                        "assignee": {
                            "type": "string",
                            "description": "New assignee",
                        },
                        "labels": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "New labels",
                        },
                        "state": {
                            "type": "string",
                            "enum": ["close", "reopen"],
                            "description": "Close or reopen the issue",
                        },
                    },
                    "required": ["issue_id", "project"],
                },
            ),
        ]

        # Add remaining read-only tools (merge requests, projects)
        gitlab_read_tools.extend([
            types.Tool(
                name="list_gitlab_merge_requests",
                description="List GitLab merge requests with filtering options",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "project": {
                            "type": "string",
                            "description": "Project path",
                        },
                        "author": {
                            "type": "string",
                            "description": "Filter by author username",
                        },
                        "assignee": {
                            "type": "string",
                            "description": "Filter by assignee username. Use '@me' for MRs assigned to you.",
                        },
                        "reviewer": {
                            "type": "string",
                            "description": "Filter by reviewer username",
                        },
                        "state": {
                            "type": "string",
                            "enum": ["opened", "merged", "closed", "all"],
                            "description": "MR state (default: 'opened')",
                        },
                        "draft": {
                            "type": "boolean",
                            "description": "Show only draft MRs",
                        },
                        "limit": {
                            "type": "number",
                            "description": "Maximum number of MRs to return (default: 20)",
                        },
                    },
                    "required": [],
                },
            ),
            types.Tool(
                name="list_gitlab_projects",
                description="List GitLab projects you have access to",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "owned": {
                            "type": "boolean",
                            "description": "Show only projects you own",
                        },
                        "member": {
                            "type": "boolean",
                            "description": "Show projects where you are a member",
                        },
                        "starred": {
                            "type": "boolean",
                            "description": "Show starred projects",
                        },
                        "limit": {
                            "type": "number",
                            "description": "Maximum number of projects to return (default: 20)",
                        },
                    },
                    "required": [],
                },
            ),
            types.Tool(
                name="get_gitlab_project",
                description="Get detailed information about a specific GitLab project",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "project": {
                            "type": "string",
                            "description": "Project path (e.g., 'group/project')",
                        },
                    },
                    "required": ["project"],
                },
            ),
        ])

        # Add read-only tools
        tools.extend(gitlab_read_tools)

        # Only add write tools if not in READ_ONLY mode
        if not gitlab_provider.READ_ONLY:
            tools.extend(gitlab_write_tools)
            logger.info("GitLab write tools enabled (create_gitlab_issue, update_gitlab_issue)")
        else:
            logger.info("GitLab write tools DISABLED (read-only mode)")

    return tools


@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict | None
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    """Handle tool execution requests."""
    args = arguments or {}

    # GitLab tools
    if name == "list_gitlab_issues":
        if not gitlab_provider.available:
            return [types.TextContent(type="text", text="Error: GitLab CLI (glab) is not available")]

        try:
            issues = await gitlab_provider.list_issues(
                project=args.get("project"),
                assignee=args.get("assignee"),
                state=args.get("state", "opened"),
                labels=args.get("labels"),
                limit=args.get("limit", 20)
            )
            return [types.TextContent(type="text", text=json.dumps(issues, indent=2))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error: {str(e)}")]

    elif name == "get_gitlab_issue":
        if not gitlab_provider.available:
            return [types.TextContent(type="text", text="Error: GitLab CLI (glab) is not available")]

        try:
            issue = await gitlab_provider.get_issue(
                issue_id=args["issue_id"],
                project=args.get("project")
            )
            return [types.TextContent(type="text", text=json.dumps(issue, indent=2))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error: {str(e)}")]

    elif name == "create_gitlab_issue":
        if not gitlab_provider.available:
            return [types.TextContent(type="text", text="Error: GitLab CLI (glab) is not available")]

        try:
            issue = await gitlab_provider.create_issue(
                title=args["title"],
                project=args["project"],
                description=args.get("description"),
                assignee=args.get("assignee"),
                labels=args.get("labels"),
                milestone=args.get("milestone")
            )
            return [types.TextContent(type="text", text=json.dumps(issue, indent=2))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error: {str(e)}")]

    elif name == "update_gitlab_issue":
        if not gitlab_provider.available:
            return [types.TextContent(type="text", text="Error: GitLab CLI (glab) is not available")]

        try:
            issue = await gitlab_provider.update_issue(
                issue_id=args["issue_id"],
                project=args["project"],
                title=args.get("title"),
                description=args.get("description"),
                assignee=args.get("assignee"),
                labels=args.get("labels"),
                state=args.get("state")
            )
            return [types.TextContent(type="text", text=json.dumps(issue, indent=2))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error: {str(e)}")]

    elif name == "list_gitlab_merge_requests":
        if not gitlab_provider.available:
            return [types.TextContent(type="text", text="Error: GitLab CLI (glab) is not available")]

        try:
            mrs = await gitlab_provider.list_merge_requests(
                project=args.get("project"),
                author=args.get("author"),
                assignee=args.get("assignee"),
                reviewer=args.get("reviewer"),
                state=args.get("state", "opened"),
                draft=args.get("draft", False),
                limit=args.get("limit", 20)
            )
            return [types.TextContent(type="text", text=json.dumps(mrs, indent=2))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error: {str(e)}")]

    elif name == "list_gitlab_projects":
        if not gitlab_provider.available:
            return [types.TextContent(type="text", text="Error: GitLab CLI (glab) is not available")]

        try:
            projects = await gitlab_provider.list_projects(
                owned=args.get("owned", False),
                member=args.get("member", False),
                starred=args.get("starred", False),
                limit=args.get("limit", 20)
            )
            return [types.TextContent(type="text", text=json.dumps(projects, indent=2))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error: {str(e)}")]

    elif name == "get_gitlab_project":
        if not gitlab_provider.available:
            return [types.TextContent(type="text", text="Error: GitLab CLI (glab) is not available")]

        try:
            project = await gitlab_provider.get_project(
                project=args["project"]
            )
            return [types.TextContent(type="text", text=json.dumps(project, indent=2))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error: {str(e)}")]

    else:
        raise ValueError(f"Unknown tool: {name}")


async def main():
    """Run the MCP server."""
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="yggdrasil",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
