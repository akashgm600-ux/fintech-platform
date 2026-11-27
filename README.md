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
4. Open http://localhost:8080.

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
curl -X POST http://localhost:8080/api/transactions -H "Content-Type: application/json" -d '{"customer_name":"Priya Sharma","transaction_type":"CREDIT","amount":1250.50,"currency":"INR"}'
```

## Next milestones
Automated tests, database migrations (Alembic), authentication, structured logs, metrics, Jenkins CI, container scanning, Terraform and AWS deployment.

## Security
Never commit `.env`. Use a secrets manager for deployed environments. Add authentication, authorization and TLS before any public exposure. This starter uses automatic table creation for learning; production should use versioned database migrations.
