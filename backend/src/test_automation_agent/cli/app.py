"""Main CLI application."""

import typer
from rich.console import Console

from test_automation_agent.cli.commands import generate, pr, repo, token

# Create main app
app = typer.Typer(
    name="taa",
    help="Test Automation Agent - Generate Playwright tests from test cases",
    no_args_is_help=True,
    rich_markup_mode="rich",
)

# Create console for rich output
console = Console()

# Add command groups
app.add_typer(token.app, name="token", help="Manage GitHub tokens")
app.add_typer(repo.app, name="repo", help="Repository operations")
app.add_typer(generate.app, name="generate", help="Generate test automation code")
app.add_typer(pr.app, name="pr", help="Pull request operations")


@app.callback()
def main_callback() -> None:
    """Test Automation Agent CLI."""
    pass


@app.command()
def version() -> None:
    """Show version information."""
    from test_automation_agent import __version__

    console.print(f"[bold blue]Test Automation Agent[/bold blue] v{__version__}")


@app.command()
def status() -> None:
    """Show current configuration status."""
    from test_automation_agent.config import settings

    console.print("\n[bold]Configuration Status[/bold]\n")

    # Check API key
    api_key_status = "✅ Configured" if settings.anthropic_api_key else "❌ Not set"
    console.print(f"  Anthropic API Key: {api_key_status}")

    # Check database
    console.print(f"  Database URL: {settings.database_url}")

    # Check model
    console.print(f"  Default LLM Model: {settings.default_llm_model}")

    console.print()


def run() -> None:
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    run()
