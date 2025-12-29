"""Pull request CLI commands."""

import asyncio
import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

app = typer.Typer(help="Pull request operations")
console = Console()


def get_session_and_service():
    """Get database session and token service."""
    from test_automation_agent.db.database import async_session_factory
    from test_automation_agent.github import TokenService

    session = async_session_factory()
    service = TokenService(session)
    return session, service


@app.command("create")
def create_pr(
    repo_url: str = typer.Option(..., "--repo", "-r", help="Repository URL"),
    token_id: int = typer.Option(..., "--token", "-t", help="GitHub token ID"),
    base_branch: str = typer.Option("main", "--base", "-b", help="Base branch for PR"),
    title: str = typer.Option(..., "--title", help="PR title"),
    files_dir: Path = typer.Option(..., "--files", "-f", help="Directory containing files to commit"),
    description: Optional[str] = typer.Option(None, "--description", "-d", help="PR description"),
    draft: bool = typer.Option(False, "--draft", help="Create as draft PR"),
    branch_name: Optional[str] = typer.Option(None, "--branch", help="Feature branch name"),
) -> None:
    """Create a pull request with files from a directory."""

    if not files_dir.exists():
        console.print(f"[red]✗[/red] Directory not found: {files_dir}")
        raise typer.Exit(1)

    # Collect files
    files_to_commit = []
    for file_path in files_dir.rglob("*"):
        if file_path.is_file() and not file_path.name.startswith("."):
            rel_path = file_path.relative_to(files_dir)
            content = file_path.read_text()
            files_to_commit.append({
                "path": str(rel_path),
                "content": content,
            })

    if not files_to_commit:
        console.print("[yellow]No files found in directory.[/yellow]")
        raise typer.Exit(1)

    console.print(f"\n[bold]Files to commit ({len(files_to_commit)}):[/bold]")
    for f in files_to_commit[:10]:
        console.print(f"  • {f['path']}")
    if len(files_to_commit) > 10:
        console.print(f"  ... and {len(files_to_commit) - 10} more")
    console.print()

    async def _create():
        from test_automation_agent.git import FileChange, FileChangeType, PRRequest, PRService

        session, service = get_session_and_service()

        try:
            client = await service.get_client(token_id)

            # Convert to FileChanges
            file_changes = [
                FileChange(
                    path=f["path"],
                    content=f["content"],
                    change_type=FileChangeType.ADDED,
                )
                for f in files_to_commit
            ]

            pr_request = PRRequest(
                repository_url=repo_url,
                base_branch=base_branch,
                files=file_changes,
                title=title,
                description=description or "",
                branch_name=branch_name or "",
                draft=draft,
            )

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task("Creating pull request...", total=None)

                pr_service = PRService(client)
                result = pr_service.create_pr_via_api(pr_request)

                progress.update(task, completed=True)

            if result.success:
                console.print(Panel(
                    f"[green]Pull request created successfully![/green]\n\n"
                    f"PR Number: #{result.pr_number}\n"
                    f"Branch: {result.branch_name}\n"
                    f"Files: {result.files_committed}\n\n"
                    f"[bold]URL:[/bold] {result.pr_url}",
                    title="✓ Success",
                ))
            else:
                console.print(f"\n[red]✗[/red] Failed to create PR: {result.error}")
                raise typer.Exit(1)

            client.close()

        finally:
            await session.close()

    asyncio.run(_create())


@app.command("from-generation")
def create_from_generation(
    generation_file: Path = typer.Argument(..., help="JSON file with generation results"),
    repo_url: str = typer.Option(..., "--repo", "-r", help="Repository URL"),
    token_id: int = typer.Option(..., "--token", "-t", help="GitHub token ID"),
    base_branch: str = typer.Option("main", "--base", "-b", help="Base branch for PR"),
    title: Optional[str] = typer.Option(None, "--title", help="PR title (auto-generated if not provided)"),
    draft: bool = typer.Option(False, "--draft", help="Create as draft PR"),
) -> None:
    """Create a PR from saved generation results."""

    if not generation_file.exists():
        console.print(f"[red]✗[/red] File not found: {generation_file}")
        raise typer.Exit(1)

    try:
        data = json.loads(generation_file.read_text())
    except json.JSONDecodeError as e:
        console.print(f"[red]✗[/red] Invalid JSON: {e}")
        raise typer.Exit(1)

    async def _create():
        from test_automation_agent.generator.models import (
            ChangeType,
            GeneratedFile,
            GeneratedFileType,
            GenerationResult,
        )
        from test_automation_agent.git import PRService

        session, service = get_session_and_service()

        try:
            client = await service.get_client(token_id)

            # Reconstruct GenerationResult from JSON
            files = []
            for f in data.get("files", []):
                files.append(GeneratedFile(
                    path=f["path"],
                    content=f["content"],
                    file_type=GeneratedFileType(f.get("file_type", "test_spec")),
                    change_type=ChangeType(f.get("change_type", "new")),
                    description=f.get("description", ""),
                ))

            gen_result = GenerationResult(
                request_id=data.get("request_id", "imported"),
                success=True,
                files=files,
                page_objects_created=data.get("page_objects_created", 0),
                page_objects_modified=data.get("page_objects_modified", 0),
                test_specs_created=data.get("test_specs_created", 0),
                test_specs_modified=data.get("test_specs_modified", 0),
                fixtures_created=data.get("fixtures_created", 0),
                tokens_used=data.get("tokens_used", 0),
                generation_time_ms=data.get("generation_time_ms", 0),
            )

            console.print(f"\n[bold]Creating PR with {len(files)} files...[/bold]\n")

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task("Creating pull request...", total=None)

                pr_service = PRService(client)
                result = pr_service.create_pr_from_generation(
                    generation_result=gen_result,
                    repository_url=repo_url,
                    base_branch=base_branch,
                    title=title,
                    draft=draft,
                )

                progress.update(task, completed=True)

            if result.success:
                console.print(Panel(
                    f"[green]Pull request created![/green]\n\n"
                    f"PR: #{result.pr_number}\n"
                    f"Branch: {result.branch_name}\n\n"
                    f"[bold]URL:[/bold] {result.pr_url}",
                    title="✓ Success",
                ))
            else:
                console.print(f"\n[red]✗[/red] Failed: {result.error}")
                raise typer.Exit(1)

            client.close()

        finally:
            await session.close()

    asyncio.run(_create())


@app.command("list")
def list_prs(
    repo_url: str = typer.Argument(..., help="Repository URL or owner/repo"),
    token_id: int = typer.Option(..., "--token", "-t", help="GitHub token ID"),
    state: str = typer.Option("open", "--state", "-s", help="PR state (open/closed/all)"),
    limit: int = typer.Option(20, "--limit", "-l", help="Maximum PRs to show"),
) -> None:
    """List pull requests in a repository."""

    async def _list():
        session, service = get_session_and_service()

        try:
            client = await service.get_client(token_id)
            repo_name = _extract_repo_name(repo_url)

            with console.status("[bold blue]Fetching pull requests..."):
                repo = client.github.get_repo(repo_name)
                prs = repo.get_pulls(state=state, sort="updated", direction="desc")

            table = Table(title=f"Pull Requests ({state})")
            table.add_column("#", style="cyan")
            table.add_column("Title", max_width=50)
            table.add_column("Author")
            table.add_column("Branch")
            table.add_column("State")

            count = 0
            for pr in prs:
                if count >= limit:
                    break

                state_badge = "[green]open[/green]" if pr.state == "open" else "[red]closed[/red]"
                if pr.merged:
                    state_badge = "[purple]merged[/purple]"

                table.add_row(
                    str(pr.number),
                    pr.title[:50] + ("..." if len(pr.title) > 50 else ""),
                    pr.user.login,
                    pr.head.ref,
                    state_badge,
                )
                count += 1

            console.print()
            console.print(table)
            console.print()

            client.close()

        finally:
            await session.close()

    asyncio.run(_list())


@app.command("show")
def show_pr(
    repo_url: str = typer.Argument(..., help="Repository URL or owner/repo"),
    pr_number: int = typer.Argument(..., help="Pull request number"),
    token_id: int = typer.Option(..., "--token", "-t", help="GitHub token ID"),
) -> None:
    """Show details of a pull request."""

    async def _show():
        session, service = get_session_and_service()

        try:
            client = await service.get_client(token_id)
            repo_name = _extract_repo_name(repo_url)

            with console.status("[bold blue]Fetching pull request..."):
                pr_info = client.get_pull_request(repo_name, pr_number)

            state_badge = "[green]open[/green]" if pr_info.state == "open" else "[red]closed[/red]"

            panel = Panel(
                f"[bold cyan]#{pr_info.number}[/bold cyan] {pr_info.title}\n\n"
                f"[bold]State:[/bold] {state_badge}\n"
                f"[bold]Branch:[/bold] {pr_info.head_branch} → {pr_info.base_branch}\n"
                f"[bold]URL:[/bold] {pr_info.html_url}\n\n"
                f"[bold]Description:[/bold]\n{pr_info.body[:500] if pr_info.body else '[dim]No description[/dim]'}{'...' if pr_info.body and len(pr_info.body) > 500 else ''}",
                title="Pull Request Details",
            )

            console.print()
            console.print(panel)

            client.close()

        finally:
            await session.close()

    asyncio.run(_show())


def _extract_repo_name(url: str) -> str:
    """Extract owner/repo from URL or return as-is."""
    url = url.rstrip("/")

    if url.startswith("https://github.com/"):
        url = url[19:]
    elif url.startswith("git@github.com:"):
        url = url[15:]

    if url.endswith(".git"):
        url = url[:-4]

    return url
