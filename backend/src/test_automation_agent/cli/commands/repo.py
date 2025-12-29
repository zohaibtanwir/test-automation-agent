"""Repository CLI commands."""

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

app = typer.Typer(help="Repository operations")
console = Console()


def get_session_and_service():
    """Get database session and token service."""
    from test_automation_agent.db.database import async_session_factory
    from test_automation_agent.github import TokenService

    session = async_session_factory()
    service = TokenService(session)
    return session, service


@app.command("list")
def list_repos(
    token_id: int = typer.Option(..., "--token", "-t", help="GitHub token ID to use"),
    visibility: Optional[str] = typer.Option(None, "--visibility", "-v", help="Filter by visibility (public/private)"),
    limit: int = typer.Option(50, "--limit", "-l", help="Maximum number of repos to show"),
) -> None:
    """List accessible repositories."""

    async def _list():
        session, service = get_session_and_service()
        try:
            client = await service.get_client(token_id)

            with console.status("[bold blue]Fetching repositories..."):
                repos = client.list_repositories(visibility=visibility, limit=limit)

            if not repos:
                console.print("\n[yellow]No repositories found.[/yellow]\n")
                return

            table = Table(title=f"Repositories ({len(repos)} found)")
            table.add_column("Name", style="cyan")
            table.add_column("Owner", style="green")
            table.add_column("Default Branch")
            table.add_column("Visibility")
            table.add_column("Description", max_width=40)

            for repo in repos:
                visibility_badge = "[red]private[/red]" if repo.private else "[green]public[/green]"
                table.add_row(
                    repo.name,
                    repo.owner,
                    repo.default_branch,
                    visibility_badge,
                    (repo.description or "")[:40] + ("..." if repo.description and len(repo.description) > 40 else ""),
                )

            console.print()
            console.print(table)
            console.print()

            client.close()
        finally:
            await session.close()

    asyncio.run(_list())


@app.command("branches")
def list_branches(
    repo_url: str = typer.Argument(..., help="Repository URL or owner/repo"),
    token_id: int = typer.Option(..., "--token", "-t", help="GitHub token ID to use"),
) -> None:
    """List branches in a repository."""

    async def _branches():
        session, service = get_session_and_service()
        try:
            client = await service.get_client(token_id)

            # Extract repo name from URL if needed
            repo_name = _extract_repo_name(repo_url)

            with console.status("[bold blue]Fetching branches..."):
                repo_info = client.get_repository(repo_name)
                branches = client.list_branches(repo_name)

            table = Table(title=f"Branches in {repo_name}")
            table.add_column("Branch", style="cyan")
            table.add_column("SHA", style="dim")
            table.add_column("Default")
            table.add_column("Protected")

            for branch in branches:
                is_default = "✓" if branch.name == repo_info.default_branch else ""
                is_protected = "🔒" if branch.protected else ""
                table.add_row(
                    branch.name,
                    branch.sha[:8],
                    is_default,
                    is_protected,
                )

            console.print()
            console.print(table)
            console.print()

            client.close()
        finally:
            await session.close()

    asyncio.run(_branches())


@app.command("analyze")
def analyze_repo(
    repo_url: str = typer.Argument(..., help="Repository URL or owner/repo"),
    token_id: int = typer.Option(..., "--token", "-t", help="GitHub token ID to use"),
    branch: Optional[str] = typer.Option(None, "--branch", "-b", help="Branch to analyze"),
    force: bool = typer.Option(False, "--force", "-f", help="Force re-analysis (skip cache)"),
) -> None:
    """Analyze a repository's test automation structure."""

    async def _analyze():
        from test_automation_agent.analyzer import AnalysisCacheService, RepoAnalyzer

        session, service = get_session_and_service()
        try:
            client = await service.get_client(token_id)

            repo_name = _extract_repo_name(repo_url)
            repo_info = client.get_repository(repo_name)
            target_branch = branch or repo_info.default_branch

            # Check cache
            cache_service = AnalysisCacheService(session)
            from_cache = False

            if not force:
                branches = client.list_branches(repo_name)
                current_sha = ""
                for b in branches:
                    if b.name == target_branch:
                        current_sha = b.sha
                        break

                cached = await cache_service.get(repo_url, target_branch, current_sha)
                if cached:
                    analysis = cached
                    from_cache = True
                    console.print("[dim]Using cached analysis[/dim]")

            if not from_cache:
                with console.status(f"[bold blue]Analyzing {repo_name}@{target_branch}..."):
                    analyzer = RepoAnalyzer(client)
                    analysis = await analyzer.analyze(repo_url, target_branch)
                    await cache_service.set(analysis)

            # Display results
            _display_analysis(analysis)

            client.close()
        finally:
            await session.close()

    asyncio.run(_analyze())


@app.command("info")
def repo_info(
    repo_url: str = typer.Argument(..., help="Repository URL or owner/repo"),
    token_id: int = typer.Option(..., "--token", "-t", help="GitHub token ID to use"),
) -> None:
    """Show repository information."""

    async def _info():
        session, service = get_session_and_service()
        try:
            client = await service.get_client(token_id)
            repo_name = _extract_repo_name(repo_url)

            with console.status("[bold blue]Fetching repository info..."):
                repo = client.get_repository(repo_name)

            panel = Panel(
                f"""[bold cyan]{repo.full_name}[/bold cyan]

{repo.description or '[dim]No description[/dim]'}

[bold]Details:[/bold]
  Owner: {repo.owner}
  Default Branch: {repo.default_branch}
  Visibility: {'Private 🔒' if repo.private else 'Public'}
  Clone URL: {repo.clone_url}
""",
                title="Repository Info",
            )
            console.print()
            console.print(panel)

            client.close()
        finally:
            await session.close()

    asyncio.run(_info())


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


def _display_analysis(analysis) -> None:
    """Display repository analysis results."""
    console.print()
    console.print(Panel(
        f"[bold]{analysis.repo_url}[/bold] @ {analysis.branch}",
        title="Repository Analysis",
    ))

    # Framework and language
    console.print(f"\n[bold]Framework:[/bold] {analysis.framework.value}")
    console.print(f"[bold]Language:[/bold] {analysis.language.value}")

    # Directory structure
    console.print("\n[bold]Directory Structure:[/bold]")
    tree = Tree("📁 root")
    if analysis.structure.pages_dir:
        tree.add(f"📁 {analysis.structure.pages_dir} (pages)")
    if analysis.structure.tests_dir:
        tree.add(f"📁 {analysis.structure.tests_dir} (tests)")
    if analysis.structure.fixtures_dir:
        tree.add(f"📁 {analysis.structure.fixtures_dir} (fixtures)")
    if analysis.structure.utils_dir:
        tree.add(f"📁 {analysis.structure.utils_dir} (utils)")
    console.print(tree)

    # Conventions
    console.print("\n[bold]Conventions:[/bold]")
    console.print(f"  Selector Strategy: {analysis.conventions.selector_strategy.value}")
    console.print(f"  Page Object Pattern: {analysis.conventions.page_object_pattern}")
    console.print(f"  Import Style: {analysis.conventions.import_style}")
    console.print(f"  File Naming: {analysis.conventions.file_naming}")
    console.print(f"  Test Naming: {analysis.conventions.test_naming}")

    # Page objects
    if analysis.page_objects:
        console.print(f"\n[bold]Page Objects ({len(analysis.page_objects)}):[/bold]")
        for po in analysis.page_objects[:5]:
            console.print(f"  • {po.class_name} ({po.path})")
        if len(analysis.page_objects) > 5:
            console.print(f"  ... and {len(analysis.page_objects) - 5} more")

    console.print()
