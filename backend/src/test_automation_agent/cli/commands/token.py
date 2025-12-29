"""Token management CLI commands."""

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="Manage GitHub tokens")
console = Console()


def get_session_and_service():
    """Get database session and token service."""
    from test_automation_agent.db.database import async_session_maker
    from test_automation_agent.github import TokenService

    session = async_session_maker()
    service = TokenService(session)
    return session, service


@app.command("add")
def add_token(
    name: str = typer.Argument(..., help="Name for the token"),
    token: str = typer.Option(
        ...,
        "--token",
        "-t",
        prompt=True,
        hide_input=True,
        help="GitHub personal access token",
    ),
    validate: bool = typer.Option(True, "--validate/--no-validate", help="Validate token with GitHub"),
) -> None:
    """Add a new GitHub token."""

    async def _add():
        session, service = get_session_and_service()
        try:
            with console.status(f"[bold blue]Adding token '{name}'..."):
                token_info = await service.add_token(
                    name=name,
                    token=token,
                    validate=validate,
                )
            console.print(f"\n[green]✓[/green] Token added successfully!")
            console.print(f"  ID: {token_info.id}")
            console.print(f"  Name: {token_info.name}")
            if token_info.scopes:
                console.print(f"  Scopes: {', '.join(token_info.scopes)}")
        except Exception as e:
            console.print(f"\n[red]✗[/red] Failed to add token: {e}")
            raise typer.Exit(1)
        finally:
            await session.close()

    asyncio.run(_add())


@app.command("list")
def list_tokens() -> None:
    """List all stored GitHub tokens."""

    async def _list():
        session, service = get_session_and_service()
        try:
            tokens = await service.list_tokens()

            if not tokens:
                console.print("\n[yellow]No tokens found.[/yellow]")
                console.print("Use 'taa token add' to add a GitHub token.\n")
                return

            table = Table(title="GitHub Tokens")
            table.add_column("ID", style="cyan")
            table.add_column("Name", style="green")
            table.add_column("Scopes")
            table.add_column("Created", style="dim")
            table.add_column("Last Used", style="dim")

            for token in tokens:
                scopes = ", ".join(token.scopes) if token.scopes else "-"
                created = token.created_at.strftime("%Y-%m-%d %H:%M") if token.created_at else "-"
                last_used = token.last_used_at.strftime("%Y-%m-%d %H:%M") if token.last_used_at else "Never"

                table.add_row(
                    str(token.id),
                    token.name,
                    scopes,
                    created,
                    last_used,
                )

            console.print()
            console.print(table)
            console.print()

        finally:
            await session.close()

    asyncio.run(_list())


@app.command("delete")
def delete_token(
    token_id: int = typer.Argument(..., help="Token ID to delete"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
) -> None:
    """Delete a GitHub token."""

    if not force:
        confirm = typer.confirm(f"Are you sure you want to delete token {token_id}?")
        if not confirm:
            console.print("[yellow]Cancelled.[/yellow]")
            raise typer.Exit(0)

    async def _delete():
        session, service = get_session_and_service()
        try:
            deleted = await service.delete_token(token_id)
            if deleted:
                console.print(f"[green]✓[/green] Token {token_id} deleted successfully.")
            else:
                console.print(f"[red]✗[/red] Token {token_id} not found.")
                raise typer.Exit(1)
        finally:
            await session.close()

    asyncio.run(_delete())


@app.command("validate")
def validate_token(
    token_id: int = typer.Argument(..., help="Token ID to validate"),
) -> None:
    """Validate a GitHub token."""

    async def _validate():
        session, service = get_session_and_service()
        try:
            with console.status("[bold blue]Validating token..."):
                result = await service.validate_token(token_id)

            if result.get("valid"):
                user = result.get("user", {})
                console.print("\n[green]✓[/green] Token is valid!")
                console.print(f"  Owner: {user.get('login', 'Unknown')}")
                console.print(f"  Name: {user.get('name', 'N/A')}")
                if user.get("scopes"):
                    console.print(f"  Scopes: {', '.join(user['scopes'])}")
            else:
                console.print(f"\n[red]✗[/red] Token is invalid: {result.get('error', 'Unknown error')}")
                raise typer.Exit(1)

        except Exception as e:
            console.print(f"\n[red]✗[/red] Validation failed: {e}")
            raise typer.Exit(1)
        finally:
            await session.close()

    asyncio.run(_validate())


@app.command("show")
def show_token(
    token_id: int = typer.Argument(..., help="Token ID to show"),
) -> None:
    """Show details of a specific token."""

    async def _show():
        session, service = get_session_and_service()
        try:
            token = await service.get_token(token_id)
            if not token:
                console.print(f"[red]✗[/red] Token {token_id} not found.")
                raise typer.Exit(1)

            console.print(f"\n[bold]Token Details[/bold]\n")
            console.print(f"  ID: {token.id}")
            console.print(f"  Name: {token.name}")
            console.print(f"  Scopes: {', '.join(token.scopes) if token.scopes else 'N/A'}")
            console.print(f"  Created: {token.created_at.strftime('%Y-%m-%d %H:%M:%S') if token.created_at else 'N/A'}")
            console.print(f"  Last Used: {token.last_used_at.strftime('%Y-%m-%d %H:%M:%S') if token.last_used_at else 'Never'}")
            console.print()

        finally:
            await session.close()

    asyncio.run(_show())
