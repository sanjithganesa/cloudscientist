# CloudScientist

**Evidence-driven cloud incident investigation using Python, FastAPI, and optional Amazon Bedrock LLM reasoning.**

CloudScientist is a research and experimentation prototype that analyses cloud incident information, correlates observed evidence, constructs an incident timeline, and evaluates possible root causes.

It provides a deterministic investigation workflow and an optional LLM-assisted workflow. A React dashboard is included in the repository.

## Features

- Evidence collection and correlation.
- Incident timeline construction.
- Root-cause hypothesis generation.
- Evidence-based hypothesis scoring.
- Supporting and contradicting evidence validation.
- Deterministic investigation API.
- Optional LLM-assisted investigation using Amazon Bedrock.
- Customer-facing API accepting explicitly supplied evidence.
- Interactive API documentation with Swagger UI.
- Docker image with a pre-cached sentence embedding model.

## Architecture

The investigation workflow uses the following components:

1. **EvidenceAgent** – processes available incident evidence.
2. **EvidenceCorrelator** – correlates observations and constructs a timeline.
3. **HypothesisScorer** – evaluates candidate explanations against evidence.
4. **InvestigatorAgent** – produces a structured investigation result.
5. **LLMInvestigator (optional)** – adds LLM-assisted reasoning using Amazon Bedrock.

### Technology stack

| Component | Technology |
|---|---|
| Backend API | Python, FastAPI |
| Data validation | Pydantic |
| LLM integration | Amazon Bedrock |
| Embeddings | Sentence Transformers |
| Machine learning runtime | CPU-only PyTorch |
| Frontend | React, Vite |
| Containerisation | Docker |

## Run with Docker

The published backend image is available on Docker Hub:

`sanjithganesa/cloudscientist-api:1.0.0`

### 1. Pull the image

```bash
docker pull sanjithganesa/cloudscientist-api:1.0.0
```

### 2. Start the API

```bash
docker run -d \
  --name cloudscientist-api \
  -p 8000:8000 \
  sanjithganesa/cloudscientist-api:1.0.0
```

### 3. Verify the application

Open the following URLs:

| Resource | URL |
|---|---|
| Swagger UI | http://localhost:8000/docs |
| OpenAPI schema | http://localhost:8000/openapi.json |

Check the container:

```bash
docker ps
docker logs cloudscientist-api
docker inspect cloudscientist-api \
  --format='{{.State.Health.Status}}'
```

The Docker health check uses the OpenAPI endpoint.

## API endpoints

### Customer-facing API

These endpoints accept incident information and explicitly supplied evidence.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/customer/investigate` | Deterministic investigation |
| POST | `/api/v1/customer/investigate/llm` | LLM-assisted investigation |

The customer request requires:

- `incident_id`
- `service`
- `severity`
- `started_at`
- `description`

Optional fields include:

- `ended_at`
- `symptoms`
- `affected_services`
- `evidence`

Evidence must be supplied by the caller. The customer-facing request does not generate simulator evidence automatically.

Use Swagger UI at `/docs` to inspect the complete request schema and submit test requests.

### Original prototype API

The original investigation endpoints are also available:

| Method | Endpoint |
|---|---|
| POST | `/api/v1/investigate` |
| POST | `/api/v1/investigate/llm` |

These endpoints use the prototype's incident request model. Their request contract is different from the customer-facing API.

## Amazon Bedrock configuration

The deterministic customer endpoint does not require Amazon Bedrock.

To enable LLM-assisted customer investigations, configure:

```bash
AWS_REGION=eu-west-3
BEDROCK_MODEL_ID=your-bedrock-model-id
```

The runtime also needs AWS credentials with permission to invoke the selected Bedrock model.

For local development, use your secure AWS credential configuration.

For AWS deployments, prefer an attached IAM role with the required Bedrock permissions.

Do not put AWS credentials, access keys, or `.env` files into the Docker image or frontend.

If Bedrock is not configured, the LLM endpoint returns HTTP 503. The deterministic endpoint remains available.

## Local development

### Backend

Use Python 3.12 and create a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install CPU-only PyTorch and the project dependencies:

```bash
python -m pip install --upgrade pip

python -m pip install \
  --index-url https://download.pytorch.org/whl/cpu \
  "torch==2.16.0+cpu"

python -m pip install -r requirements.txt
```

Start the FastAPI application:

```bash
uvicorn app.api.main:app --reload
```

Open http://localhost:8000/docs.

### Frontend

The React dashboard source is located in the `dashboard/` directory.

Refer to the dashboard's package configuration for its development scripts and dependencies. The frontend communicates with the backend API; it is not included in the published backend Docker image.

## Documentation

For instructions on running the Docker image and integrating it with a React frontend, see:

[CloudScientist Docker and React Usage Guide](docs/CloudScientist_Docker_React_Usage_Guide.pdf)

## Security and limitations

CloudScientist is a prototype for research, experimentation, and evaluation. It is not presented as a production-ready incident management platform.

Before exposing it to production traffic, evaluate and implement appropriate controls, including:

- Authentication and authorization.
- HTTPS and secure network access.
- Rate limiting.
- Input validation and data protection.
- Operational monitoring and logging.
- Appropriate isolation of customer data.

Each deployment is responsible for its own AWS account, credentials, IAM permissions, and Bedrock model access.

## License

No license has been specified. All rights and reuse permissions remain subject to the repository owner's terms until a license is added.
