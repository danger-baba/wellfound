#!/usr/bin/env python3
"""
Formbricks Challenge - Main CLI Entry Point

A command-line tool for managing Formbricks local instances and
seeding them with realistic data generated using LLMs.

Usage:
    python main.py formbricks up          # Start Formbricks locally
    python main.py formbricks down        # Stop Formbricks
    python main.py formbricks generate    # Generate realistic data
    python main.py formbricks seed        # Fill Formbricks with data
"""

import sys
import click
from rich.console import Console

# Import command modules
from formbricks_challenge.commands import up as up_cmd
from formbricks_challenge.commands import down as down_cmd
from formbricks_challenge.commands import generate as generate_cmd
from formbricks_challenge.commands import seed as seed_cmd

console = Console()


@click.group()
def cli():
    """
    Formbricks Challenge CLI Tool

    A comprehensive tool for running Formbricks locally and seeding it
    with realistic survey data generated using LLMs.
    """
    pass


@cli.group()
def formbricks():
    """Formbricks management commands."""
    pass


@formbricks.command()
def up():
    """
    Start Formbricks locally using Docker Compose.

    This command will:
    - Validate your configuration
    - Pull the latest Formbricks Docker images
    - Start PostgreSQL and Formbricks containers
    - Wait for services to be healthy

    Example:
        python main.py formbricks up
    """
    try:
        exit_code = up_cmd.run()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Unexpected error:[/bold red] {e}")
        sys.exit(1)


@formbricks.command()
@click.option(
    '--remove-volumes',
    is_flag=True,
    help='Remove data volumes (WARNING: This will delete all data)'
)
def down(remove_volumes):
    """
    Stop Formbricks and clean up containers.

    This command will:
    - Stop all Formbricks containers
    - Remove containers
    - Optionally remove data volumes (with --remove-volumes flag)

    Examples:
        python main.py formbricks down
        python main.py formbricks down --remove-volumes
    """
    try:
        exit_code = down_cmd.run(remove_volumes=remove_volumes)
        sys.exit(exit_code)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Unexpected error:[/bold red] {e}")
        sys.exit(1)


@formbricks.command()
def generate():
    """
    Generate realistic survey data using LLMs.

    This command will:
    - Use OpenAI API to generate 5 unique, realistic surveys
    - Generate 10 user profiles with Manager/Owner roles
    - Generate at least 1 realistic response per survey
    - Ensure logical consistency between ratings and text feedback
    - Save all data to JSON files in generated_data/

    Requirements:
    - OPENAI_API_KEY must be set in .env file

    Example:
        python main.py formbricks generate
    """
    try:
        exit_code = generate_cmd.run()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Unexpected error:[/bold red] {e}")
        sys.exit(1)


@formbricks.command()
def seed():
    """
    Fill Formbricks with generated data using APIs only.

    This command will:
    - Read generated data from generated_data/ directory
    - Create surveys using the Management API
    - Attempt to create users with appropriate permissions
    - Create survey responses using the Client API
    - Provide detailed progress and error reporting

    Requirements:
    - Formbricks must be running (use 'up' command first)
    - Data must be generated (use 'generate' command first)
    - FORMBRICKS_API_KEY must be set in .env file

    Example:
        python main.py formbricks seed
    """
    try:
        exit_code = seed_cmd.run()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Unexpected error:[/bold red] {e}")
        sys.exit(1)


@cli.command()
def version():
    """Display version information."""
    console.print("[bold cyan]Formbricks Challenge CLI[/bold cyan]")
    console.print("Version: 1.0.0")
    console.print("Author: Vishal Kumar Jha")
    console.print("\nA tool for running Formbricks locally and seeding with realistic data.")


if __name__ == '__main__':
    cli()
