from rich.console import Console
from rich.panel import Panel
from formbricks_challenge.config.settings import settings
from formbricks_challenge.utils.docker_manager import DockerManager

console = Console()


def run() -> int:
    console.print("\n[bold cyan]Formbricks Challenge - UP Command[/bold cyan]\n")

    errors = settings.validate_for_up()
    if errors:
        console.print("[bold red]Configuration errors:[/bold red]")
        for error in errors:
            console.print(f"  {error}")
        console.print("\n[yellow]Check your .env file.[/yellow]")
        return 1

    docker_manager = DockerManager(settings.docker_compose_file)

    if not docker_manager.check_docker_available():
        console.print("[bold red]Error:[/bold red] Docker is not available.")
        return 1

    if docker_manager.is_running():
        console.print("[yellow]Formbricks is already running.[/yellow]")
        return 0

    success = docker_manager.up(wait_for_health=True)

    if not success:
        console.print("\n[bold red]Failed to start Formbricks.[/bold red]")
        console.print("Check logs: docker compose -p formbricks-challenge logs")
        return 1

    console.print()
    console.print(Panel.fit(
        "Formbricks is running\n\n"
        f"Web Interface: {settings.webapp_url}\n"
        f"API Endpoint: {settings.formbricks_url}/api\n"
        f"MailHog: http://localhost:8025\n\n"
        "Next Steps:\n"
        "1. Visit web interface and create account\n"
        "2. Generate API key from Settings\n"
        "3. Add to .env as FORMBRICKS_API_KEY\n"
        "4. Run: python main.py formbricks generate\n"
        "5. Run: python main.py formbricks seed",
        title="Formbricks Started",
        border_style="green"
    ))

    return 0
