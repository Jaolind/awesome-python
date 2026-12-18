"""ghtool: små kommandoer til mine GitHub-repos."""

import click

from ghtool.client import open_issues


@click.group()
def cli() -> None:
    """Små kommandoer til mine GitHub-repos."""


@cli.command()
@click.argument("repo")
def issues(repo: str) -> None:
    """Vis åbne issues i REPO (owner/navn)."""
    for issue in open_issues(repo):
        click.echo(f"#{issue['number']} {issue['title']}")
