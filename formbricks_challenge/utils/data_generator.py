"""
Data generation utilities using LLMs to create realistic survey data.

This module uses OpenAI's API to generate realistic surveys, users,
and survey responses that are contextually coherent and high-quality.
"""

import json
from typing import Dict, List, Any
from openai import OpenAI
from faker import Faker
from rich.console import Console

console = Console()
fake = Faker()


class DataGenerator:
    """Generates realistic data for Formbricks using LLMs."""

    def __init__(self, api_key: str):
        """
        Initialize the data generator.

        Args:
            api_key: OpenAI API key
        """
        self.client = OpenAI(api_key=api_key)
        self.fake = Faker()

    def generate_surveys(self, count: int = 5) -> List[Dict[str, Any]]:
        """
        Generate realistic survey structures using LLM.

        Args:
            count: Number of surveys to generate

        Returns:
            List of survey configurations
        """
        console.print(f"\n[bold blue]Generating {count} realistic surveys using LLM...[/bold blue]")

        prompt = f"""Generate {count} unique, realistic survey configurations for different use cases.
Each survey should be for a real-world scenario (e.g., customer satisfaction, employee feedback,
product research, event feedback, user onboarding).

For each survey, provide:
1. A clear, professional name
2. A brief welcome message
3. 5-8 diverse, well-crafted questions of different types:
   - Multiple choice questions (rating scales, single choice)
   - Open-ended text questions
   - NPS (Net Promoter Score) questions
   - Matrix/rating questions

Ensure logical consistency: questions should flow naturally and make sense together.
Make the surveys feel like they're from real companies conducting professional research.

Return ONLY a JSON array with this exact structure:
[
  {{
    "name": "Survey Name",
    "welcomeCard": {{
      "enabled": true,
      "headline": "Welcome headline",
      "description": "Welcome message"
    }},
    "questions": [
      {{
        "type": "rating",
        "headline": "Question text",
        "required": true,
        "scale": "number",
        "range": 5,
        "lowerLabel": "Not likely",
        "upperLabel": "Very likely"
      }},
      {{
        "type": "openText",
        "headline": "Question text",
        "required": false,
        "placeholder": "Please share your thoughts..."
      }}
    ],
    "thankYouCard": {{
      "enabled": true,
      "headline": "Thank you!",
      "description": "Thank you message"
    }}
  }}
]

Question types to use: "rating", "openText", "multipleChoiceSingle", "nps"
Be creative but professional. No Lorem Ipsum."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional survey designer. Generate realistic, "
                                   "high-quality survey data in valid JSON format."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=4000
            )

            content = response.choices[0].message.content.strip()

            # Remove markdown code blocks if present
            if content.startswith('```'):
                content = content.split('```')[1]
                if content.startswith('json'):
                    content = content[4:]
                content = content.strip()

            surveys = json.loads(content)
            console.print(f"[green]✓[/green] Generated {len(surveys)} surveys")

            return surveys

        except Exception as e:
            console.print(f"[red]✗ Error generating surveys: {e}[/red]")
            # Return fallback data
            return self._get_fallback_surveys()

    def generate_users(self, count: int = 10) -> List[Dict[str, Any]]:
        """
        Generate realistic user profiles.

        Args:
            count: Number of users to generate

        Returns:
            List of user data
        """
        console.print(f"\n[bold blue]Generating {count} realistic users...[/bold blue]")

        users = []
        roles = ['Manager', 'Owner']

        for i in range(count):
            user = {
                'email': self.fake.email(),
                'name': self.fake.name(),
                'role': roles[i % len(roles)],  # Alternate between Manager and Owner
                'attributes': {
                    'company': self.fake.company(),
                    'department': self.fake.random_element([
                        'Engineering', 'Product', 'Marketing', 'Sales',
                        'Customer Success', 'Operations', 'HR'
                    ]),
                    'location': self.fake.city(),
                    'joinedDate': self.fake.date_between(start_date='-2y', end_date='today').isoformat()
                }
            }
            users.append(user)

        console.print(f"[green]✓[/green] Generated {len(users)} users")
        return users

    def generate_responses(
        self,
        surveys: List[Dict[str, Any]],
        responses_per_survey: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Generate realistic survey responses using LLM.

        Args:
            surveys: List of survey configurations
            responses_per_survey: Number of responses per survey

        Returns:
            List of response data
        """
        console.print(
            f"\n[bold blue]Generating {responses_per_survey} response(s) per survey using LLM...[/bold blue]"
        )

        all_responses = []

        for survey in surveys:
            survey_name = survey.get('name', 'Unnamed Survey')
            console.print(f"Generating responses for: {survey_name}")

            for _ in range(responses_per_survey):
                response = self._generate_single_response(survey)
                if response:
                    all_responses.append(response)

        console.print(f"[green]✓[/green] Generated {len(all_responses)} total responses")
        return all_responses

    def _generate_single_response(self, survey: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a single realistic response for a survey using LLM.

        Args:
            survey: Survey configuration

        Returns:
            Response data
        """
        questions = survey.get('questions', [])

        # Build a prompt for the LLM to generate realistic responses
        prompt = f"""Generate a realistic response to this survey: "{survey.get('name', 'Survey')}"

Questions:
"""
        for idx, q in enumerate(questions):
            q_type = q.get('type', 'openText')
            headline = q.get('headline', 'Question')
            prompt += f"{idx + 1}. [{q_type}] {headline}\n"

            if q_type == 'rating':
                prompt += f"   Scale: 1-{q.get('range', 5)}\n"
            elif q_type == 'nps':
                prompt += f"   Scale: 0-10 (NPS)\n"
            elif q_type == 'multipleChoiceSingle' and 'choices' in q:
                prompt += f"   Options: {', '.join(q['choices'])}\n"

        prompt += """
Generate a realistic, coherent response where:
1. Numerical ratings align with the sentiment in text responses
2. If someone gives a low rating, their text feedback should explain why
3. If someone gives a high rating, their feedback should be positive
4. NPS scores should match the overall sentiment
5. Responses should feel like they're from a real person with consistent opinions

Return ONLY a JSON object with this structure:
{
  "finished": true,
  "data": {
    "question_id_1": "answer value",
    "question_id_2": "answer value"
  }
}

For question IDs, use "q1", "q2", etc.
For rating questions, return a number (e.g., 4)
For NPS, return a number 0-10
For text questions, return a realistic text response (2-5 sentences)
For multiple choice, return the selected option text
"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are simulating a real user responding to a survey. "
                                   "Generate realistic, coherent responses where numerical ratings "
                                   "logically align with text feedback. Return only valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.9,  # Higher temperature for more diverse responses
                max_tokens=1000
            )

            content = response.choices[0].message.content.strip()

            # Remove markdown code blocks if present
            if content.startswith('```'):
                content = content.split('```')[1]
                if content.startswith('json'):
                    content = content[4:]
                content = content.strip()

            response_data = json.loads(content)

            # Add survey reference
            response_data['surveyName'] = survey.get('name')

            return response_data

        except Exception as e:
            console.print(f"[yellow]⚠ Error generating response: {e}. Using fallback.[/yellow]")
            return self._get_fallback_response(survey)

    def _get_fallback_response(self, survey: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a simple fallback response if LLM fails."""
        questions = survey.get('questions', [])
        data = {}

        for idx, question in enumerate(questions):
            q_id = f"q{idx + 1}"
            q_type = question.get('type', 'openText')

            if q_type == 'rating':
                data[q_id] = self.fake.random_int(min=3, max=5)
            elif q_type == 'nps':
                data[q_id] = self.fake.random_int(min=7, max=10)
            elif q_type == 'openText':
                data[q_id] = self.fake.sentence(nb_words=12)
            elif q_type == 'multipleChoiceSingle' and 'choices' in question:
                data[q_id] = self.fake.random_element(question['choices'])

        return {
            'surveyName': survey.get('name'),
            'finished': True,
            'data': data
        }

    def _get_fallback_surveys(self) -> List[Dict[str, Any]]:
        """Provide fallback survey data if LLM generation fails."""
        return [
            {
                "name": "Customer Satisfaction Survey",
                "welcomeCard": {
                    "enabled": True,
                    "headline": "We Value Your Feedback",
                    "description": "Help us improve by sharing your experience"
                },
                "questions": [
                    {
                        "type": "nps",
                        "headline": "How likely are you to recommend us to a friend?",
                        "required": True,
                        "lowerLabel": "Not likely",
                        "upperLabel": "Very likely"
                    },
                    {
                        "type": "rating",
                        "headline": "How satisfied are you with our service?",
                        "required": True,
                        "scale": "number",
                        "range": 5,
                        "lowerLabel": "Not satisfied",
                        "upperLabel": "Very satisfied"
                    },
                    {
                        "type": "openText",
                        "headline": "What could we do better?",
                        "required": False,
                        "placeholder": "Your suggestions here..."
                    }
                ],
                "thankYouCard": {
                    "enabled": True,
                    "headline": "Thank You!",
                    "description": "We appreciate your feedback"
                }
            }
        ]
