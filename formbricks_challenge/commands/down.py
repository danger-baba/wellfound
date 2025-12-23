from rich.console import Console
from rich.prompt import Confirm
from formbricks_challenge.config.settings import settings
from formbricks_challenge.utils.docker_manager import DockerManager

console = Console()


def run(remove_volumes: bool = False) -> int:
    console.print("\n[bold cyan]Formbricks Challenge - DOWN Command[/bold cyan]\n")

    docker_manager = DockerManager(settings.docker_compose_file)

    if not docker_manager.check_docker_available():
        console.print("[bold red]Error:[/bold red] Docker is not available.")
        return 1

    if not docker_manager.is_running():
        console.print("[yellow]Formbricks is not running.[/yellow]")
        return 0

    if remove_volumes:
        confirmed = Confirm.ask(
            "[yellow]This will delete all data. Continue?[/yellow]",
            default=False
        )
        if not confirmed:
            console.print("Cancelled.")
            return 0

    success = docker_manager.down(remove_volumes=remove_volumes)

    if not success:
        console.print("\n[bold red]Failed to stop Formbricks.[/bold red]")
        return 1

    console.print("\nFormbricks stopped successfully.")

    if not remove_volumes:
        console.print("\nNote: Data volumes preserved. Use '--remove-volumes' to delete.")

    return 0
