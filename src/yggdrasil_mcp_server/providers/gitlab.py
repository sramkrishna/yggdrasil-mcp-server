"""GitLab provider using glab CLI."""

import asyncio
import json
import logging
import shutil
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class GitLabProvider:
    """Provider for GitLab integration using glab CLI."""

    # READ-ONLY MODE: Prevent any write operations to GitLab
    # Set to False to enable write operations (create/update issues, merge requests, etc.)
    READ_ONLY = True

    def __init__(self):
        """Initialize GitLab provider."""
        self.available = self._check_glab_available()
        if self.available:
            mode = "read-only mode" if self.READ_ONLY else "read-write mode"
            logger.info(f"GitLab provider initialized (glab CLI found, {mode})")
        else:
            logger.warning("GitLab provider unavailable (glab CLI not found)")

    def _check_glab_available(self) -> bool:
        """Check if glab CLI is available."""
        return shutil.which("glab") is not None

    async def _run_glab(self, args: List[str]) -> Dict[str, Any]:
        """
        Run glab command and return JSON output.

        Args:
            args: Command arguments for glab

        Returns:
            Parsed JSON output from glab

        Raises:
            RuntimeError: If glab command fails
        """
        if not self.available:
            raise RuntimeError("glab CLI is not available")

        cmd = ["glab"] + args
        logger.debug(f"Running command: {' '.join(cmd)}")

        try:
            # Run from /tmp to avoid GITLAB_HOST conflicts with git remotes
            # in the current directory (e.g., if current dir is a GitHub repo)
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd="/tmp"
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                error_msg = stderr.decode().strip()
                logger.error(f"glab command failed: {error_msg}")
                raise RuntimeError(f"glab command failed: {error_msg}")

            output = stdout.decode().strip()
            if not output:
                return {}

            # Try to parse as JSON
            try:
                return json.loads(output)
            except json.JSONDecodeError:
                # If not JSON, return as text
                return {"text": output}

        except FileNotFoundError:
            raise RuntimeError("glab command not found. Please install glab CLI.")
        except Exception as e:
            logger.error(f"Error running glab: {e}")
            raise

    async def list_issues(
        self,
        project: Optional[str] = None,
        assignee: Optional[str] = None,
        state: str = "opened",
        labels: Optional[List[str]] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        List GitLab issues.

        Args:
            project: Project path (e.g., "group/project"), None for all projects
            assignee: Filter by assignee username, "@me" for current user
            state: Issue state: "opened", "closed", or "all"
            labels: Filter by labels
            limit: Maximum number of issues to return

        Returns:
            List of issues
        """
        args = ["issue", "list", "--output", "json"]

        if project:
            args.extend(["--repo", project])

        if assignee:
            args.extend(["--assignee", assignee])

        # glab uses --closed flag for closed issues, --opened is default
        if state == "closed":
            args.append("--closed")
        # "opened" is default, no flag needed
        # "all" means show both, no state filter

        if labels:
            for label in labels:
                args.extend(["--label", label])

        args.extend(["--per-page", str(limit)])

        result = await self._run_glab(args)

        # glab returns a list directly
        if isinstance(result, list):
            return result
        return []

    async def get_issue(
        self,
        issue_id: str,
        project: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get detailed information about a specific issue.

        Args:
            issue_id: Issue ID or IID
            project: Project path (required if using IID)

        Returns:
            Issue details
        """
        args = ["issue", "view", issue_id, "--output", "json"]

        if project:
            args.extend(["--repo", project])

        return await self._run_glab(args)

    async def create_issue(
        self,
        title: str,
        project: str,
        description: Optional[str] = None,
        assignee: Optional[str] = None,
        labels: Optional[List[str]] = None,
        milestone: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new GitLab issue.

        Args:
            title: Issue title
            project: Project path (e.g., "group/project")
            description: Issue description
            assignee: Assign to user
            labels: Issue labels
            milestone: Milestone title

        Returns:
            Created issue details
        """
        if self.READ_ONLY:
            raise RuntimeError(
                "GitLab write operations are disabled (READ_ONLY mode). "
                "Cannot create issues. Set READ_ONLY=False in gitlab.py to enable writes."
            )

        args = ["issue", "create", "--repo", project, "--title", title, "--output", "json"]

        if description:
            args.extend(["--description", description])

        if assignee:
            args.extend(["--assignee", assignee])

        if labels:
            args.extend(["--label", ",".join(labels)])

        if milestone:
            args.extend(["--milestone", milestone])

        return await self._run_glab(args)

    async def update_issue(
        self,
        issue_id: str,
        project: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        assignee: Optional[str] = None,
        labels: Optional[List[str]] = None,
        state: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update an existing GitLab issue.

        Args:
            issue_id: Issue ID or IID
            project: Project path
            title: New title
            description: New description
            assignee: New assignee
            labels: New labels
            state: New state ("close" or "reopen")

        Returns:
            Updated issue details
        """
        if self.READ_ONLY:
            raise RuntimeError(
                "GitLab write operations are disabled (READ_ONLY mode). "
                "Cannot update issues. Set READ_ONLY=False in gitlab.py to enable writes."
            )

        args = ["issue", "update", issue_id, "--repo", project, "--output", "json"]

        if title:
            args.extend(["--title", title])

        if description:
            args.extend(["--description", description])

        if assignee:
            args.extend(["--assignee", assignee])

        if labels:
            args.extend(["--label", ",".join(labels)])

        if state == "close":
            args.append("--lock-discussion")  # Close issue
        elif state == "reopen":
            args.append("--unlock-discussion")  # Reopen issue

        return await self._run_glab(args)

    async def list_merge_requests(
        self,
        project: Optional[str] = None,
        author: Optional[str] = None,
        assignee: Optional[str] = None,
        reviewer: Optional[str] = None,
        state: str = "opened",
        draft: bool = False,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        List GitLab merge requests.

        Args:
            project: Project path
            author: Filter by author
            assignee: Filter by assignee
            reviewer: Filter by reviewer
            state: MR state: "opened", "merged", "closed", or "all"
            draft: Show only draft MRs
            limit: Maximum number of MRs to return

        Returns:
            List of merge requests
        """
        args = ["mr", "list", "--output", "json"]

        if project:
            args.extend(["--repo", project])

        if author:
            args.extend(["--author", author])

        if assignee:
            args.extend(["--assignee", assignee])

        if reviewer:
            args.extend(["--reviewer", reviewer])

        if state != "all":
            args.extend(["--state", state])

        if draft:
            args.append("--draft")

        args.extend(["--per-page", str(limit)])

        result = await self._run_glab(args)

        if isinstance(result, list):
            return result
        return []

    async def list_projects(
        self,
        owned: bool = False,
        member: bool = False,
        starred: bool = False,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        List GitLab projects.

        Args:
            owned: Show only owned projects
            member: Show projects where user is a member
            starred: Show starred projects
            limit: Maximum number of projects to return

        Returns:
            List of projects
        """
        args = ["repo", "list", "--output", "json"]

        if owned:
            args.append("--mine")
        elif member:
            args.append("--member")

        if starred:
            args.append("--starred")

        args.extend(["--per-page", str(limit)])

        result = await self._run_glab(args)

        if isinstance(result, list):
            return result
        return []

    async def get_project(self, project: str) -> Dict[str, Any]:
        """
        Get detailed project information.

        Args:
            project: Project path

        Returns:
            Project details
        """
        args = ["repo", "view", project, "--output", "json"]
        return await self._run_glab(args)
