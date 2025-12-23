import requests
import time
from typing import Dict, List, Any, Optional
from rich.console import Console

console = Console()


class FormbricksAPIClient:
    def __init__(self, base_url: str, api_key: str):
        if base_url.startswith('http://'):
            self.base_url = base_url.replace('http://', 'https://').rstrip('/')
            self.fallback_url = base_url.rstrip('/')
        else:
            self.base_url = base_url.rstrip('/')
            self.fallback_url = None

        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({
            'x-api-key': api_key,
            'Content-Type': 'application/json'
        })
        self.session.verify = False
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        max_retries: int = 3
    ) -> Optional[Dict]:
        url = f"{self.base_url}{endpoint}"

        for attempt in range(max_retries):
            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    json=data,
                    params=params,
                    timeout=30
                )

                if response.status_code in [200, 201]:
                    return response.json()
                elif response.status_code == 404:
                    console.print(f"[yellow]Endpoint not found: {endpoint}[/yellow]")
                    return None
                elif response.status_code == 401:
                    console.print("[red]Authentication failed. Check API key.[/red]")
                    return None
                elif response.status_code >= 500:
                    if attempt < max_retries - 1:
                        wait_time = 2 ** attempt
                        console.print(f"[yellow]Server error, retrying in {wait_time}s...[/yellow]")
                        time.sleep(wait_time)
                        continue
                    else:
                        console.print(f"[red]Server error: {response.text}[/red]")
                        return None
                else:
                    console.print(f"[red]Request failed ({response.status_code}): {response.text}[/red]")
                    return None

            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    console.print(f"[yellow]Connection error, retrying in {wait_time}s...[/yellow]")
                    time.sleep(wait_time)
                    continue
                else:
                    console.print(f"[red]Connection error: {e}[/red]")
                    return None

        return None

    def get_environment_id(self) -> Optional[str]:
        endpoints_to_try = [
            '/api/v1/management/environments',
            '/api/v1/environments',
        ]

        for endpoint in endpoints_to_try:
            result = self._make_request('GET', endpoint)
            if result:
                if isinstance(result, dict):
                    if 'data' in result and len(result['data']) > 0:
                        return result['data'][0]['id']
                    elif 'id' in result:
                        return result['id']
                elif isinstance(result, list) and len(result) > 0:
                    return result[0]['id']

        console.print("[yellow]Could not determine environment ID[/yellow]")
        return None

    def create_survey(self, survey_data: Dict[str, Any]) -> Optional[Dict]:
        endpoint = '/api/v1/management/surveys'
        result = self._make_request('POST', endpoint, data=survey_data)

        if result:
            console.print(f"Created survey: {survey_data.get('name', 'Unnamed')}")

        return result

    def create_user(self, user_data: Dict[str, Any]) -> Optional[Dict]:
        endpoints_to_try = [
            '/api/v1/management/people',
            '/api/v1/management/users',
        ]

        for endpoint in endpoints_to_try:
            result = self._make_request('POST', endpoint, data=user_data)
            if result:
                console.print(f"Created user: {user_data.get('email', 'Unknown')}")
                return result

        console.print("[yellow]Could not create user via API[/yellow]")
        return None

    def create_response(self, environment_id: str, response_data: Dict[str, Any]) -> Optional[Dict]:
        endpoint = f'/api/v1/client/{environment_id}/responses'

        result = self._make_request('POST', endpoint, data=response_data)
        if result:
            survey_id = response_data.get('surveyId', 'unknown')
            console.print(f"Created response for survey: {survey_id}")
            return result

        console.print("[yellow]Could not create response[/yellow]")
        return None

    def get_surveys(self) -> Optional[List[Dict]]:
        endpoint = '/api/v1/management/surveys'
        result = self._make_request('GET', endpoint)

        if result:
            if isinstance(result, dict) and 'data' in result:
                return result['data']
            elif isinstance(result, list):
                return result

        return None

    def health_check(self) -> bool:
        import socket
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

        try:
            # Simple socket check first
            if self.base_url.startswith('https://localhost'):
                # Extract port
                parts = self.base_url.split(':')
                port = int(parts[-1]) if len(parts) > 2 else 443
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(2)
                result = sock.connect_ex(('localhost', port))
                sock.close()
                if result == 0:
                    return True

            # Try HTTP request
            response = requests.get(f"{self.base_url}/", timeout=5, verify=False)
            if response.status_code in [200, 302, 304, 400, 404]:  # Accept more codes
                return True

            # Try fallback URL if available
            if self.fallback_url:
                response = requests.get(f"{self.fallback_url}/", timeout=5)
                return response.status_code in [200, 302, 304, 400, 404]

            return False
        except Exception:
            # Try fallback URL if HTTPS fails
            if self.fallback_url:
                try:
                    response = requests.get(f"{self.fallback_url}/", timeout=5)
                    return response.status_code in [200, 302, 304, 400, 404]
                except:
                    pass
            return False
