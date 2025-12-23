import json
import time
import uuid
from typing import Dict, List, Any
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from formbricks_challenge.config.settings import settings
from formbricks_challenge.utils.api_client import FormbricksAPIClient

console = Console()


def run() -> int:
    console.print("\n[bold cyan]Formbricks Challenge - SEED Command[/bold cyan]\n")

    errors = settings.validate_for_seed()
    if errors:
        console.print("[bold red]Configuration errors:[/bold red]")
        for error in errors:
            console.print(f"  {error}")
        console.print("\n[yellow]Make sure Formbricks is running and data is generated.[/yellow]")
        return 1

    console.print(f"Connecting to Formbricks at: {settings.formbricks_url}")
    api_client = FormbricksAPIClient(settings.formbricks_url, settings.formbricks_api_key)

    console.print("Checking API connectivity...")
    if not api_client.health_check():
        console.print("[yellow]Health check failed, will attempt to proceed...[/yellow]")
    else:
        console.print("API connection successful")

    console.print()

    console.print("Loading generated data...")
    surveys_data = _load_json_file(settings.generated_data_dir / 'surveys.json')
    users_data = _load_json_file(settings.generated_data_dir / 'users.json')
    responses_data = _load_json_file(settings.generated_data_dir / 'responses.json')

    if not all([surveys_data, users_data, responses_data]):
        console.print("[red]Failed to load data files[/red]")
        return 1

    console.print(f"Loaded {len(surveys_data)} surveys, {len(users_data)} users, {len(responses_data)} responses\n")

    stats = {
        'surveys_created': 0,
        'users_created': 0,
        'responses_created': 0,
        'errors': []
    }

    console.print("[bold]Step 1/3: Creating Surveys[/bold]")
    created_surveys = _seed_surveys(api_client, surveys_data, stats)

    if not created_surveys:
        console.print("[red]Failed to create any surveys[/red]")
        return 1

    console.print("\n[bold]Step 2/3: Creating Users[/bold]")
    _seed_users(api_client, users_data, stats)

    console.print("\n[bold]Step 3/3: Creating Survey Responses[/bold]")

    environment_id = None
    if created_surveys:
        environment_id = created_surveys[0].get('environmentId')

    if not environment_id:
        console.print("[yellow]Could not get environment ID - skipping response creation[/yellow]")
    else:
        console.print(f"Using environment ID: {environment_id}")
        _seed_responses(api_client, environment_id, created_surveys, responses_data, stats)

    _display_results(stats)

    if stats['surveys_created'] < 5:
        console.print("\n[yellow]Warning: Less than 5 surveys created[/yellow]")

    if stats['responses_created'] < stats['surveys_created']:
        console.print("\n[yellow]Warning: Not all surveys have responses[/yellow]")

    return 0 if stats['surveys_created'] >= 5 else 1


def _load_json_file(file_path) -> List[Dict[str, Any]]:
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        console.print(f"[red]Error loading {file_path}: {e}[/red]")
        return []


def _enrich_questions(questions: List[Dict]) -> List[Dict]:
    enriched = []
    for q in questions:
        question = q.copy()

        if 'id' not in question:
            question['id'] = str(uuid.uuid4()).replace('-', '')[:24]

        qtype = question.get('type', 'openText')
        type_to_input_type = {
            'openText': 'text',
            'nps': 'nps',
            'rating': 'rating',
            'multipleChoiceSingle': 'text',
            'multipleChoiceMulti': 'text'
        }

        if 'inputType' not in question:
            question['inputType'] = type_to_input_type.get(qtype, 'text')

        if 'subheader' in question and isinstance(question['subheader'], str):
            question['subheader'] = {'default': question['subheader']}

        if 'choices' in question and isinstance(question['choices'], list):
            enriched_choices = []
            for choice in question['choices']:
                if isinstance(choice, dict):
                    choice_copy = choice.copy()
                    if 'id' not in choice_copy:
                        choice_copy['id'] = str(uuid.uuid4()).replace('-', '')[:16]
                    enriched_choices.append(choice_copy)
                else:
                    enriched_choices.append({
                        'id': str(uuid.uuid4()).replace('-', '')[:16],
                        'label': {'default': str(choice)}
                    })
            question['choices'] = enriched_choices

        enriched.append(question)

    return enriched


def _seed_surveys(api_client: FormbricksAPIClient, surveys_data: List[Dict], stats: Dict) -> List[Dict]:
    created_surveys = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console
    ) as progress:
        task = progress.add_task("Creating surveys...", total=len(surveys_data))

        for survey_data in surveys_data:
            try:
                questions = _enrich_questions(survey_data.get('questions', []))

                payload = {
                    'name': survey_data.get('name', 'Untitled Survey'),
                    'type': 'link',
                    'status': 'inProgress',
                    'welcomeCard': survey_data.get('welcomeCard', {}),
                    'questions': questions,
                    'thankYouCard': survey_data.get('thankYouCard', {}),
                    'autoClose': None,
                    'redirectUrl': None,
                }

                result = api_client.create_survey(payload)

                if result:
                    survey_result = result.get('data', result) if isinstance(result, dict) else result

                    created_surveys.append({
                        'id': survey_result.get('id'),
                        'name': survey_data.get('name'),
                        'environmentId': survey_result.get('environmentId'),
                        'original_data': survey_data
                    })
                    stats['surveys_created'] += 1
                else:
                    stats['errors'].append(f"Failed to create survey: {survey_data.get('name')}")

                time.sleep(0.5)

            except Exception as e:
                error_msg = f"Error creating survey '{survey_data.get('name')}': {e}"
                stats['errors'].append(error_msg)
                console.print(f"[yellow]{error_msg}[/yellow]")

            progress.update(task, advance=1)

    return created_surveys


def _seed_users(api_client: FormbricksAPIClient, users_data: List[Dict], stats: Dict) -> None:
    console.print("[yellow]Note:[/yellow] User creation via API may not be supported.")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console
    ) as progress:
        task = progress.add_task("Creating users...", total=len(users_data))

        for user_data in users_data:
            try:
                payload = {
                    'email': user_data.get('email'),
                    'name': user_data.get('name'),
                    'role': user_data.get('role', 'Manager'),
                }

                result = api_client.create_user(payload)

                if result:
                    stats['users_created'] += 1

                time.sleep(0.3)

            except Exception:
                pass

            progress.update(task, advance=1)

    if stats['users_created'] > 0:
        console.print(f"Created {stats['users_created']} users")
    else:
        console.print("[yellow]User creation via API not supported.[/yellow]")


def _seed_responses(api_client: FormbricksAPIClient, environment_id: str,
                   created_surveys: List[Dict], responses_data: List[Dict], stats: Dict) -> None:
    survey_map = {s['name']: s for s in created_surveys}

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console
    ) as progress:
        task = progress.add_task("Creating responses...", total=len(responses_data))

        for response_data in responses_data:
            try:
                survey_name = response_data.get('surveyName')
                if not survey_name or survey_name not in survey_map:
                    stats['errors'].append(
                        f"Cannot find survey for response: {survey_name}"
                    )
                    progress.update(task, advance=1)
                    continue

                survey = survey_map[survey_name]
                survey_id = survey['id']

                payload = {
                    'surveyId': survey_id,
                    'finished': response_data.get('finished', True),
                    'data': response_data.get('data', {}),
                    'meta': {
                        'source': 'API Seeding',
                        'url': 'https://localhost:3443'
                    }
                }

                result = api_client.create_response(environment_id, payload)

                if result:
                    stats['responses_created'] += 1
                else:
                    stats['errors'].append(f"Failed to create response for survey: {survey_name}")

                time.sleep(0.5)

            except Exception as e:
                error_msg = f"Error creating response: {e}"
                stats['errors'].append(error_msg)

            progress.update(task, advance=1)


def _display_results(stats: Dict) -> None:
    console.print()
    console.print(Panel.fit(
        f"Seeding completed\n\n"
        f"Successfully Created:\n"
        f"  {stats['surveys_created']} surveys\n"
        f"  {stats['users_created']} users\n"
        f"  {stats['responses_created']} survey responses\n\n"
        f"Errors: {len(stats['errors'])}",
        title="Seeding Results",
        border_style="green" if len(stats['errors']) == 0 else "yellow"
    ))

    if stats['errors']:
        console.print("\nErrors encountered:")
        for error in stats['errors'][:5]:
            console.print(f"  {error}")
        if len(stats['errors']) > 5:
            console.print(f"  ... and {len(stats['errors']) - 5} more errors")

    console.print(f"\nVisit Formbricks: {settings.formbricks_url}")
