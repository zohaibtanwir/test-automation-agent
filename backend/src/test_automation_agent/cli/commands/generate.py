"""Code generation CLI commands."""

import asyncio
import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.syntax import Syntax
from rich.table import Table

app = typer.Typer(help="Generate test automation code")
console = Console()


def get_session_and_service():
    """Get database session and token service."""
    from test_automation_agent.db.database import async_session_factory
    from test_automation_agent.github import TokenService

    session = async_session_factory()
    service = TokenService(session)
    return session, service


@app.command("from-file")
def generate_from_file(
    test_file: Path = typer.Argument(..., help="Path to test case file (markdown or JSON)"),
    repo_url: str = typer.Option(..., "--repo", "-r", help="Target repository URL"),
    token_id: int = typer.Option(..., "--token", "-t", help="GitHub token ID to use"),
    branch: Optional[str] = typer.Option(None, "--branch", "-b", help="Target branch"),
    output_dir: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory for generated files"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview without writing files"),
) -> None:
    """Generate test automation from a test case file."""

    if not test_file.exists():
        console.print(f"[red]✗[/red] File not found: {test_file}")
        raise typer.Exit(1)

    async def _generate():
        from test_automation_agent.analyzer import RepoAnalyzer
        from test_automation_agent.config import settings
        from test_automation_agent.generator import (
            GenerationEngine,
            GenerationRequest,
            TestCaseFormat,
            TestCaseInput,
        )
        from test_automation_agent.llm import AnthropicClient

        if not settings.anthropic_api_key:
            console.print("[red]✗[/red] Anthropic API key not configured.")
            console.print("Set ANTHROPIC_API_KEY environment variable.")
            raise typer.Exit(1)

        session, service = get_session_and_service()

        try:
            client = await service.get_client(token_id)

            # Read test cases from file
            content = test_file.read_text()
            test_cases = _parse_test_file(content, test_file.suffix)

            if not test_cases:
                console.print("[red]✗[/red] No test cases found in file.")
                raise typer.Exit(1)

            console.print(f"\n[bold]Found {len(test_cases)} test case(s)[/bold]\n")

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                # Analyze repository
                task1 = progress.add_task("Analyzing repository...", total=None)
                analyzer = RepoAnalyzer(client)
                repo_analysis = await analyzer.analyze(repo_url, branch)
                progress.update(task1, completed=True, description="Repository analyzed ✓")

                # Create LLM client
                llm_client = AnthropicClient(
                    api_key=settings.anthropic_api_key,
                    model=settings.default_llm_model,
                )

                # Create generation context
                task2 = progress.add_task("Generating code...", total=None)
                generation_context = GenerationEngine.create_context_from_analysis(
                    repo_analysis.to_dict()
                )

                # Create request
                gen_request = GenerationRequest(
                    request_id=f"cli-{test_file.stem}",
                    test_cases=test_cases,
                    context=generation_context,
                )

                # Generate
                engine = GenerationEngine(llm_client)
                result = await engine.generate(gen_request)
                progress.update(task2, completed=True, description="Code generated ✓")

                await llm_client.close()

            if not result.success:
                console.print(f"\n[red]✗[/red] Generation failed: {result.error}")
                raise typer.Exit(1)

            # Display results
            _display_generation_results(result, dry_run)

            # Write files if not dry run
            if not dry_run and output_dir:
                _write_generated_files(result.files, output_dir)

            client.close()

        finally:
            await session.close()

    asyncio.run(_generate())


@app.command("from-text")
def generate_from_text(
    title: str = typer.Option(..., "--title", help="Test case title"),
    content: str = typer.Option(..., "--content", "-c", help="Test case content/steps"),
    repo_url: str = typer.Option(..., "--repo", "-r", help="Target repository URL"),
    token_id: int = typer.Option(..., "--token", "-t", help="GitHub token ID to use"),
    branch: Optional[str] = typer.Option(None, "--branch", "-b", help="Target branch"),
    output_dir: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview without writing"),
) -> None:
    """Generate test automation from inline text."""

    async def _generate():
        from test_automation_agent.analyzer import RepoAnalyzer
        from test_automation_agent.config import settings
        from test_automation_agent.generator import (
            GenerationEngine,
            GenerationRequest,
            TestCaseFormat,
            TestCaseInput,
        )
        from test_automation_agent.llm import AnthropicClient

        if not settings.anthropic_api_key:
            console.print("[red]✗[/red] Anthropic API key not configured.")
            raise typer.Exit(1)

        session, service = get_session_and_service()

        try:
            client = await service.get_client(token_id)

            test_cases = [
                TestCaseInput(
                    id="cli-inline-1",
                    title=title,
                    content=content,
                    format=TestCaseFormat.TRADITIONAL,
                )
            ]

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task1 = progress.add_task("Analyzing repository...", total=None)
                analyzer = RepoAnalyzer(client)
                repo_analysis = await analyzer.analyze(repo_url, branch)
                progress.update(task1, completed=True, description="Repository analyzed ✓")

                llm_client = AnthropicClient(
                    api_key=settings.anthropic_api_key,
                    model=settings.default_llm_model,
                )

                task2 = progress.add_task("Generating code...", total=None)
                generation_context = GenerationEngine.create_context_from_analysis(
                    repo_analysis.to_dict()
                )

                gen_request = GenerationRequest(
                    request_id="cli-inline",
                    test_cases=test_cases,
                    context=generation_context,
                )

                engine = GenerationEngine(llm_client)
                result = await engine.generate(gen_request)
                progress.update(task2, completed=True, description="Code generated ✓")

                await llm_client.close()

            if not result.success:
                console.print(f"\n[red]✗[/red] Generation failed: {result.error}")
                raise typer.Exit(1)

            _display_generation_results(result, dry_run)

            if not dry_run and output_dir:
                _write_generated_files(result.files, output_dir)

            client.close()

        finally:
            await session.close()

    asyncio.run(_generate())


@app.command("preview")
def preview_file(
    test_file: Path = typer.Argument(..., help="Path to test case file"),
) -> None:
    """Preview test cases from a file without generating."""

    if not test_file.exists():
        console.print(f"[red]✗[/red] File not found: {test_file}")
        raise typer.Exit(1)

    content = test_file.read_text()
    test_cases = _parse_test_file(content, test_file.suffix)

    if not test_cases:
        console.print("[yellow]No test cases found in file.[/yellow]")
        return

    console.print(f"\n[bold]Test Cases ({len(test_cases)})[/bold]\n")

    for i, tc in enumerate(test_cases, 1):
        panel = Panel(
            f"[bold]Title:[/bold] {tc.title}\n"
            f"[bold]Format:[/bold] {tc.format.value}\n"
            f"[bold]Tags:[/bold] {', '.join(tc.tags) if tc.tags else 'None'}\n\n"
            f"[bold]Content:[/bold]\n{tc.content[:500]}{'...' if len(tc.content) > 500 else ''}",
            title=f"Test Case {i}",
        )
        console.print(panel)
        console.print()


def _parse_test_file(content: str, suffix: str) -> list:
    """Parse test cases from file content."""
    from test_automation_agent.generator import TestCaseFormat, TestCaseInput

    test_cases = []

    if suffix.lower() == ".json":
        try:
            data = json.loads(content)
            if isinstance(data, list):
                for i, tc in enumerate(data):
                    test_cases.append(TestCaseInput(
                        id=tc.get("id", f"tc-{i+1}"),
                        title=tc.get("title", f"Test Case {i+1}"),
                        content=tc.get("content", tc.get("steps", "")),
                        format=TestCaseFormat(tc.get("format", "traditional")),
                        tags=tc.get("tags", []),
                    ))
            elif isinstance(data, dict):
                test_cases.append(TestCaseInput(
                    id=data.get("id", "tc-1"),
                    title=data.get("title", "Test Case"),
                    content=data.get("content", data.get("steps", "")),
                    format=TestCaseFormat(data.get("format", "traditional")),
                    tags=data.get("tags", []),
                ))
        except json.JSONDecodeError:
            pass
    else:
        # Treat as markdown - use whole content as single test case
        lines = content.strip().split("\n")
        title = lines[0].lstrip("#").strip() if lines else "Test Case"
        test_cases.append(TestCaseInput(
            id="tc-1",
            title=title,
            content=content,
            format=TestCaseFormat.TRADITIONAL,
        ))

    return test_cases


def _display_generation_results(result, dry_run: bool) -> None:
    """Display generation results."""
    console.print()
    console.print(Panel(
        f"[green]Generation successful![/green]\n\n"
        f"Files generated: {len(result.files)}\n"
        f"Page objects: {result.page_objects_created} new, {result.page_objects_modified} modified\n"
        f"Test specs: {result.test_specs_created} new, {result.test_specs_modified} modified\n"
        f"Fixtures: {result.fixtures_created} new\n\n"
        f"Tokens used: {result.tokens_used}\n"
        f"Time: {result.generation_time_ms:.0f}ms",
        title="Generation Results",
    ))

    if result.files:
        console.print("\n[bold]Generated Files:[/bold]\n")

        table = Table()
        table.add_column("Path", style="cyan")
        table.add_column("Type")
        table.add_column("Status")
        table.add_column("Lines")

        for f in result.files:
            lines = len(f.content.split("\n"))
            status = "[green]new[/green]" if f.change_type.value == "new" else "[yellow]modified[/yellow]"
            table.add_row(f.path, f.file_type.value, status, str(lines))

        console.print(table)

        if dry_run:
            console.print("\n[yellow]Dry run - no files written[/yellow]")

            # Show preview of first file
            if result.files:
                console.print("\n[bold]Preview of first file:[/bold]\n")
                first_file = result.files[0]
                syntax = Syntax(
                    first_file.content[:1000] + ("..." if len(first_file.content) > 1000 else ""),
                    "typescript",
                    theme="monokai",
                    line_numbers=True,
                )
                console.print(Panel(syntax, title=first_file.path))


def _write_generated_files(files, output_dir: Path) -> None:
    """Write generated files to output directory."""
    output_dir.mkdir(parents=True, exist_ok=True)

    for f in files:
        file_path = output_dir / f.path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(f.content)
        console.print(f"  [green]✓[/green] Written: {file_path}")

    console.print(f"\n[green]✓[/green] All files written to {output_dir}")
