"""
Docker management utilities for running Formbricks via Docker Compose.

This module provides functions to start, stop, and check the status
of Formbricks containers using Docker Compose.
"""

import subprocess
import time
from pathlib import Path
from typing import Tuple
from rich.console import Console

console = Console()


class DockerManager:
    """Manages Docker Compose operations for Formbricks."""

    def __init__(self, compose_file: Path):
        """
        Initialize the Docker manager.

        Args:
            compose_file: Path to the docker-compose.yml file
        """
        self.compose_file = compose_file
        self.project_name = "formbricks-challenge"

    def _run_command(self, command: list[str], check: bool = True) -> Tuple[int, str, str]:
        """
        Run a shell command and return the result.

        Args:
            command: Command to run as a list of strings
            check: Whether to raise an exception on non-zero exit code

        Returns:
            Tuple of (return_code, stdout, stderr)
        """
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=check,
                cwd=self.compose_file.parent
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.CalledProcessError as e:
            return e.returncode, e.stdout or "", e.stderr or ""

    def check_docker_available(self) -> bool:
        """
        Check if Docker and Docker Compose are available.

        Returns:
            True if Docker is available, False otherwise
        """
        returncode, _, _ = self._run_command(['docker', '--version'], check=False)
        if returncode != 0:
            return False

        returncode, _, _ = self._run_command(['docker', 'compose', 'version'], check=False)
        return returncode == 0

    def is_running(self) -> bool:
        """
        Check if Formbricks containers are running.

        Returns:
            True if containers are running, False otherwise
        """
        returncode, stdout, _ = self._run_command(
            ['docker', 'compose', '-f', str(self.compose_file), '-p', self.project_name, 'ps', '-q'],
            check=False
        )

        if returncode != 0:
            return False

        container_ids = stdout.strip().split('\n')
        return bool(container_ids and container_ids[0])

    def up(self, wait_for_health: bool = True) -> bool:
        """
        Start Formbricks containers using Docker Compose.

        Args:
            wait_for_health: Whether to wait for health checks to pass

        Returns:
            True if successful, False otherwise
        """
        console.print("\n[bold blue]Starting Formbricks...[/bold blue]")

        # Pull latest images
        console.print("Pulling latest images...")
        returncode, _, stderr = self._run_command(
            ['docker', 'compose', '-f', str(self.compose_file), '-p', self.project_name, 'pull'],
            check=False
        )

        if returncode != 0:
            console.print(f"[yellow]Warning: Failed to pull images: {stderr}[/yellow]")

        # Start containers
        console.print("Starting containers...")
        returncode, stdout, stderr = self._run_command(
            ['docker', 'compose', '-f', str(self.compose_file), '-p', self.project_name, 'up', '-d'],
            check=False
        )

        if returncode != 0:
            console.print(f"[bold red]Error starting containers:[/bold red]\n{stderr}")
            return False

        console.print("[green]✓[/green] Containers started successfully")

        if wait_for_health:
            return self._wait_for_healthy()

        return True

    def _wait_for_healthy(self, max_wait: int = 120) -> bool:
        """
        Wait for Formbricks to become healthy.

        Args:
            max_wait: Maximum time to wait in seconds

        Returns:
            True if healthy, False if timeout
        """
        console.print(f"\nWaiting for Formbricks to be ready (max {max_wait}s)...")

        start_time = time.time()
        with console.status("[bold green]Checking health status...") as status:
            while time.time() - start_time < max_wait:
                # Check if formbricks container is healthy
                returncode, stdout, _ = self._run_command(
                    [
                        'docker', 'inspect',
                        '--format', '{{.State.Health.Status}}',
                        'formbricks-app'
                    ],
                    check=False
                )

                if returncode == 0 and 'healthy' in stdout.strip():
                    console.print("[green]✓[/green] Formbricks is healthy and ready!")
                    return True

                time.sleep(5)

        console.print("[yellow]⚠[/yellow] Timeout waiting for health check, but containers are running")
        console.print("Check logs with: docker compose -p formbricks-challenge logs -f")
        return True

    def down(self, remove_volumes: bool = False) -> bool:
        """
        Stop and remove Formbricks containers.

        Args:
            remove_volumes: Whether to remove volumes (data will be lost)

        Returns:
            True if successful, False otherwise
        """
        console.print("\n[bold blue]Stopping Formbricks...[/bold blue]")

        command = ['docker', 'compose', '-f', str(self.compose_file), '-p', self.project_name, 'down']

        if remove_volumes:
            command.append('-v')
            console.print("[yellow]⚠ Removing volumes - all data will be lost[/yellow]")

        returncode, stdout, stderr = self._run_command(command, check=False)

        if returncode != 0:
            console.print(f"[bold red]Error stopping containers:[/bold red]\n{stderr}")
            return False

        console.print("[green]✓[/green] Formbricks stopped successfully")
        return True

    def logs(self, follow: bool = False, service: str = None) -> bool:
        """
        Show logs from Formbricks containers.

        Args:
            follow: Whether to follow logs (stream)
            service: Specific service to show logs for

        Returns:
            True if successful, False otherwise
        """
        command = ['docker', 'compose', '-f', str(self.compose_file), '-p', self.project_name, 'logs']

        if follow:
            command.append('-f')

        if service:
            command.append(service)

        returncode, _, stderr = self._run_command(command, check=False)

        return returncode == 0

    def get_status(self) -> str:
        """
        Get the status of Formbricks containers.

        Returns:
            Status information as a string
        """
        returncode, stdout, _ = self._run_command(
            ['docker', 'compose', '-f', str(self.compose_file), '-p', self.project_name, 'ps'],
            check=False
        )

        if returncode != 0:
            return "Error getting container status"

        return stdout
