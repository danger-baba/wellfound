"""
Configuration settings for the Formbricks Challenge.

This module handles all configuration loading from environment variables
and provides a centralized configuration object.
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(dotenv_path=env_path)


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self):
        # Formbricks Configuration
        self.formbricks_url: str = os.getenv('FORMBRICKS_URL', 'http://localhost:3000')
        self.webapp_url: str = os.getenv('WEBAPP_URL', 'http://localhost:3000')
        self.nextauth_url: str = os.getenv('NEXTAUTH_URL', 'http://localhost:3000')

        # Security Keys
        self.nextauth_secret: Optional[str] = os.getenv('NEXTAUTH_SECRET')
        self.encryption_key: Optional[str] = os.getenv('ENCRYPTION_KEY')
        self.cron_secret: Optional[str] = os.getenv('CRON_SECRET')

        # Database
        self.database_url: str = os.getenv(
            'DATABASE_URL',
            'postgresql://postgres:postgres@localhost:5432/formbricks?schema=public'
        )
        self.postgres_password: str = os.getenv('POSTGRES_PASSWORD', 'postgres')

        # OpenAI API
        self.openai_api_key: Optional[str] = os.getenv('OPENAI_API_KEY')

        # Formbricks API
        self.formbricks_api_key: Optional[str] = os.getenv('FORMBRICKS_API_KEY')

        # Paths
        self.project_root: Path = Path(__file__).parent.parent.parent
        self.generated_data_dir: Path = self.project_root / 'generated_data'
        self.docker_compose_file: Path = self.project_root / 'docker-compose.yml'

        # Ensure generated data directory exists
        self.generated_data_dir.mkdir(exist_ok=True)

    def validate_for_up(self) -> list[str]:
        """Validate settings required for 'up' command."""
        errors = []

        if not self.nextauth_secret:
            errors.append("NEXTAUTH_SECRET is required. Generate with: openssl rand -base64 32")

        if not self.encryption_key:
            errors.append("ENCRYPTION_KEY is required. Generate with: openssl rand -base64 32")

        if not self.cron_secret:
            errors.append("CRON_SECRET is required. Generate with: openssl rand -base64 32")

        if not self.docker_compose_file.exists():
            errors.append(f"docker-compose.yml not found at {self.docker_compose_file}")

        return errors

    def validate_for_generate(self) -> list[str]:
        """Validate settings required for 'generate' command."""
        errors = []

        if not self.openai_api_key:
            errors.append("OPENAI_API_KEY is required for data generation")

        return errors

    def validate_for_seed(self) -> list[str]:
        """Validate settings required for 'seed' command."""
        errors = []

        if not self.formbricks_api_key:
            errors.append(
                "FORMBRICKS_API_KEY is required. "
                "Please log into Formbricks and generate an API key from Settings."
            )

        # Check if generated data exists
        surveys_file = self.generated_data_dir / 'surveys.json'
        users_file = self.generated_data_dir / 'users.json'
        responses_file = self.generated_data_dir / 'responses.json'

        if not surveys_file.exists():
            errors.append(
                f"Generated surveys data not found at {surveys_file}. "
                "Run 'python main.py formbricks generate' first."
            )

        if not users_file.exists():
            errors.append(
                f"Generated users data not found at {users_file}. "
                "Run 'python main.py formbricks generate' first."
            )

        if not responses_file.exists():
            errors.append(
                f"Generated responses data not found at {responses_file}. "
                "Run 'python main.py formbricks generate' first."
            )

        return errors


# Global settings instance
settings = Settings()
