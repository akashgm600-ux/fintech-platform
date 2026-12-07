# FinTech Transaction Platform

A learning full-stack demo using React, FastAPI, PostgreSQL and Docker Compose.

> This is not a payment processor. It does not connect to banks or move real money.

## Architecture
Browser → Nginx/React frontend → FastAPI backend → PostgreSQL

## Requirements
- Git
- Docker Desktop with Docker Compose
- VS Code or another editor

## Run locally
1. Copy `.env.example` to `.env`.
2. Change `POSTGRES_PASSWORD` in `.env` to a strong local password.
3. Run `docker compose up --build -d`.
4. Open http://localhost:8081 (or set `FRONTEND_PORT` in `.env` to use a different host port).

Useful commands:
```bash
docker compose ps
docker compose logs -f
docker compose down
```
Do not use `docker compose down -v` unless you intend to delete the database volume and all stored demo transactions.

## Endpoints
- `GET /health` — API health
- `GET /ready` — database readiness
- `POST /api/transactions` — create demo transaction
- `GET /api/transactions` — list transactions
- `GET /api/transactions/{id}` — fetch transaction
- `GET /api/summary` — dashboard totals

Example:
```bash
curl -X POST http://localhost:8081/api/transactions -H "Content-Type: application/json" -d '{"customer_name":"Priya Sharma","transaction_type":"CREDIT","amount":1250.50,"currency":"INR"}'
```

## Jenkins CI Pipeline
`Jenkinsfile` runs the full CI workflow:
1. Checkout and source commit/image tagging (`fintech-platform-backend:<sha>`, `fintech-platform-frontend:<sha>`).
2. Preflight checks (Git, Docker, Docker Compose, Trivy).
3. Backend unit tests (`pytest` inside `python:3.12-slim` with JUnit XML reporting).
4. Trivy filesystem and container image security scans (`HIGH`, `CRITICAL`).
5. Docker Compose integration tests on isolated project `fintech-ci-<build>` (host port `18081` → container `8080`), verifying PostgreSQL, backend `/health` & `/ready`, Nginx config, and frontend proxy responses.
6. On `main`, authenticates to Amazon ECR Public (`public.ecr.aws`) via `amazon/aws-cli` and pushes `backend-<sha>`, `backend-latest`, `frontend-<sha>`, and `frontend-latest` to `public.ecr.aws/e1f6u2p1/fintech-platform-api`.
7. Ephemeral Compose stack & volume cleanup (`down -v --remove-orphans`) and Trivy JSON report archiving.

### Jenkins Prerequisites
- Jenkins **Secret text** credentials with IDs:
  - `postgres-ci-password`
  - `aws-access-key-id` (IAM user with `ecr-public:*` / `sts:GetServiceBearerToken` push permissions)
  - `aws-secret-access-key`
- A Linux/Docker-capable Jenkins agent with Docker, Docker Compose v2, and access to `/var/run/docker.sock`.
- *(Optional)* SonarQube stages are currently disabled in `Jenkinsfile`; `docker-compose.tools.yml` is available to run a local SonarQube server on port `9000` if you enable them.

## Next milestones
Database migrations (Alembic), authentication, structured logs, metrics, Terraform and AWS deployment.

## Security
Never commit `.env`. Use a secrets manager for deployed environments. Add authentication, authorization and TLS before any public exposure. This starter uses automatic table creation for learning; production should use versioned database migrations.
