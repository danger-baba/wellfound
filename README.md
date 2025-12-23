# Formbricks Challenge

CLI tool to run Formbricks locally and seed it with realistic survey data using LLMs.

## Setup

### Prerequisites
- Docker Desktop
- Python 3.8+
- OpenAI API Key

### Install

```bash
pip install -r requirements.txt
cp .env.example .env
```

### Configure .env

Generate secrets and add them to `.env`:

```bash
openssl rand -base64 32  # for NEXTAUTH_SECRET
openssl rand -base64 32  # for ENCRYPTION_KEY
openssl rand -base64 32  # for CRON_SECRET
```

Add your OpenAI API key to `.env` as well.

## Usage

### 1. Start Formbricks

```bash
python main.py formbricks up
```

Starts Formbricks at http://localhost:3000

### 2. Get API Key

1. Go to http://localhost:3000
2. Create an account
3. Go to Settings → API Keys
4. Create a new API key
5. Add it to `.env` as `FORMBRICKS_API_KEY`

### 3. Generate Data

```bash
python main.py formbricks generate
```

Generates:
- 5 realistic surveys (different types: customer satisfaction, product feedback, etc.)
- 10 users with Manager/Owner roles
- Realistic responses for each survey

The LLM makes sure ratings match the feedback (e.g., low ratings get negative comments).

Data is saved to `generated_data/` as JSON files.

### 4. Seed Formbricks

```bash
python main.py formbricks seed
```

Uses Formbricks APIs to create the surveys, users, and responses.

### 5. Stop

```bash
python main.py formbricks down
```

## Project Structure

```
├── main.py                       # CLI entry point
├── formbricks_challenge/
│   ├── commands/                 # up, down, generate, seed
│   ├── utils/
│   │   ├── docker_manager.py     # Docker compose operations
│   │   ├── api_client.py         # Formbricks API wrapper
│   │   └── data_generator.py     # LLM data generation
│   └── config/
│       └── settings.py           # Config & validation
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Implementation Notes

### API Client

The API client tries multiple endpoint patterns since the Formbricks API structure varies:

```python
endpoints_to_try = [
    '/api/v1/management/surveys',
    '/api/v1/surveys',
]
```

Includes retry logic with exponential backoff for network errors.

### Data Generation

Uses GPT-4 Mini for cost-effectiveness. The prompts emphasize:
- Logical consistency (ratings match text feedback)
- Professional, realistic content (no Lorem Ipsum)
- Diverse survey types and questions

Falls back to Faker for basic data if LLM fails.

### Requirements Met

- ✅ 5 unique surveys
- ✅ 1+ response per survey
- ✅ 10 users with Manager/Owner permissions
- ✅ API-only (no database manipulation)
- ✅ Realistic, coherent data

## Troubleshooting

**Docker not starting?**
```bash
docker --version
docker compose version
docker compose -p formbricks-challenge logs
```

**Missing API key?**
Make sure you created it in Formbricks UI and added to `.env`

**Data generation fails?**
Check your OpenAI API key and quota

---

Built for the nuerona.io technical challenge.
