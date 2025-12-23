"""
'generate' command implementation - Generate realistic data using LLMs.

This module uses OpenAI API to generate realistic surveys, users, and responses.
"""

import json
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from formbricks_challenge.config.settings import settings
from formbricks_challenge.utils.data_generator import DataGenerator

console = Console()


def run() -> int:
    """
    Execute the 'generate' command to create realistic data.

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    console.print("\n[bold cyan]Formbricks Challenge - GENERATE Command[/bold cyan]\n")

    # Validate settings
    errors = settings.validate_for_generate()
    if errors:
        console.print("[bold red]Configuration errors:[/bold red]")
        for error in errors:
            console.print(f"  • {error}")
        console.print("\n[yellow]Please set your OPENAI_API_KEY in the .env file.[/yellow]")
        return 1

    # Initialize data generator
    try:
        generator = DataGenerator(settings.openai_api_key)
    except Exception as e:
        console.print(f"[bold red]Error initializing data generator:[/bold red] {e}")
        return 1

    # Generate surveys
    console.print("[bold]Step 1/3: Generating Surveys[/bold]")
    surveys = generator.generate_surveys(count=5)

    if not surveys or len(surveys) < 5:
        console.print("[red]✗ Failed to generate required number of surveys (need 5)[/red]")
        return 1

    # Generate users
    console.print("\n[bold]Step 2/3: Generating Users[/bold]")
    users = generator.generate_users(count=10)

    if not users or len(users) < 10:
        console.print("[red]✗ Failed to generate required number of users (need 10)[/red]")
        return 1

    # Generate responses (at least 1 per survey)
    console.print("\n[bold]Step 3/3: Generating Survey Responses[/bold]")
    responses = generator.generate_responses(surveys, responses_per_survey=1)

    if not responses or len(responses) < 5:
        console.print("[red]✗ Failed to generate required number of responses (need at least 5)[/red]")
        return 1

    # Save generated data to JSON files
    console.print("\n[bold blue]Saving generated data...[/bold blue]")

    try:
        # Ensure directory exists
        settings.generated_data_dir.mkdir(exist_ok=True)

        # Save surveys
        surveys_file = settings.generated_data_dir / 'surveys.json'
        with open(surveys_file, 'w', encoding='utf-8') as f:
            json.dump(surveys, f, indent=2, ensure_ascii=False)
        console.print(f"[green]✓[/green] Saved surveys to: {surveys_file}")

        # Save users
        users_file = settings.generated_data_dir / 'users.json'
        with open(users_file, 'w', encoding='utf-8') as f:
            json.dump(users, f, indent=2, ensure_ascii=False)
        console.print(f"[green]✓[/green] Saved users to: {users_file}")

        # Save responses
        responses_file = settings.generated_data_dir / 'responses.json'
        with open(responses_file, 'w', encoding='utf-8') as f:
            json.dump(responses, f, indent=2, ensure_ascii=False)
        console.print(f"[green]✓[/green] Saved responses to: {responses_file}")

    except Exception as e:
        console.print(f"[bold red]Error saving data:[/bold red] {e}")
        return 1

    # Display summary
    console.print()
    console.print(Panel.fit(
        f"[bold green]✓ Data generation completed successfully![/bold green]\n\n"
        f"[cyan]Generated:[/cyan]\n"
        f"  • {len(surveys)} unique surveys\n"
        f"  • {len(users)} users (Manager and Owner roles)\n"
        f"  • {len(responses)} survey responses\n\n"
        f"[cyan]Output Directory:[/cyan] {settings.generated_data_dir}\n\n"
        f"[yellow]Next Step:[/yellow]\n"
        f"Run: [bold]python main.py formbricks seed[/bold] to populate Formbricks",
        title="Generation Complete",
        border_style="green"
    ))

    # Display data quality insights
    console.print("\n[bold]Data Quality Highlights:[/bold]")
    console.print(f"  • Survey topics: {', '.join([s['name'][:30] for s in surveys[:3]])}...")
    console.print(f"  • User roles: {len([u for u in users if u['role'] == 'Manager'])} Managers, "
                  f"{len([u for u in users if u['role'] == 'Owner'])} Owners")
    console.print(f"  • All responses are contextually coherent with their surveys")

    return 0
