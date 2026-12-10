
# FinTech Transaction Platform

A full-stack FinTech demo platform built using React, FastAPI, PostgreSQL, Docker, Kubernetes, Jenkins and Argo CD.

This project demonstrates an end-to-end DevOps workflow with Jenkins for Continuous Integration (CI) and GitOps with Argo CD for Continuous Delivery (CD).

> This is a learning project, not a payment processor. It does not connect to banks or move real money.

## Architecture

### Application Architecture

Browser → React/Vite + Nginx → FastAPI → PostgreSQL

Redis is deployed as a Kubernetes service for planned application integration.

### DevOps Architecture

Developer → GitHub → Jenkins CI → Amazon ECR → GitOps Manifest Update → Argo CD → Kubernetes

## Technology Stack

| Category | Technology |
|---|---|
| Frontend | React, Vite, Nginx |
| Backend | Python, FastAPI |
| Database | PostgreSQL 17 |
| Cache | Redis |
| Containers | Docker, Docker Compose |
| Orchestration | Kubernetes, Minikube |
| CI | Jenkins |
| GitOps CD | Argo CD |
| Image Registry | Amazon ECR Public |
| Security Scanning | Trivy |
| Configuration | Kustomize |
| Source Control | Git, GitHub |

## Repository Structure

```text
fintech-platform/
├── backend/
│   ├── app/
│   ├── tests/
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   └── nginx.conf
│
├── deployment/
│   ├── argocd/
│   │   ├── applications/
│   │   ├── projects/
│   │   └── root/
│   │
│   ├── kubernetes/
│   │   ├── base/
│   │   └── overlays/
│   │       ├── dev/
│   │       ├── qa/
│   │       └── prod/
│   │
│   ├── PROMOTION.md
│   └── ROLLBACK.md
│
├── Jenkinsfile
├── docker-compose.yml
├── docker-compose.tools.yml
└── README.md
```

## Local Development

Requirements:
- Git
- Docker
- Docker Compose v2

### Start the application

1. Copy `.env.example` to `.env`.
2. Configure a strong local PostgreSQL password.
3. Start the application:

```bash
docker compose up --build -d
```

Frontend:
http://localhost:8081

### Useful Docker commands

```bash
docker compose ps
docker compose logs -f
docker compose down
```

Do not use `docker compose down -v` unless you intend to delete the local database volume.

## Application Endpoints

| Endpoint | Purpose |
|---|---|
| GET /health | Application health |
| GET /ready | Database readiness |
| POST /api/transactions | Create transaction |
| GET /api/transactions | List transactions |
| GET /api/transactions/{id} | Fetch transaction |
| GET /api/summary | Transaction summary |

## Jenkins Continuous Integration

The Jenkinsfile implements the CI pipeline.

### Pipeline stages

1. Checkout source code.
2. Identify Git commit and generate image tags.
3. Detect GitOps-only commits to prevent unnecessary CI rebuilds.
4. Preflight validation.
5. Backend unit tests using pytest.
6. Trivy filesystem scanning.
7. Docker image build for backend and frontend.
8. Trivy container image scanning.
9. Docker Compose integration testing.
10. Push versioned Docker images to Amazon ECR.
11. Update Dev Kustomize image tags.
12. Commit and push GitOps manifest changes to GitHub.

### ECR Image Naming

Registry:

```text
public.ecr.aws/e1f6u2p1/fintech-platform-api
```

Backend:

```text
backend-<git-commit-sha>
```

Frontend:

```text
frontend-<git-commit-sha>
```

Jenkins uses the same Git commit SHA for traceability between application source and Docker images.

## GitOps Continuous Delivery

Argo CD continuously monitors the Git repository for desired-state changes.

### App of Apps Architecture

The root Argo CD Application manages the child Applications:

- fintech-dev
- fintech-qa
- fintech-prod

The AppProject is bootstrapped separately.

### Environment Strategy

| Environment | Deployment Strategy |
|---|---|
| Development | Automated sync, self-heal and pruning |
| QA | Manual synchronization |
| Production | Manual synchronization and controlled promotion |

### Deployment Flow

1. Developer pushes application changes to GitHub.
2. Jenkins builds, tests and scans the application.
3. Jenkins publishes backend and frontend images to ECR.
4. Jenkins updates the Dev Kustomize image tags.
5. Jenkins commits the manifest changes to GitHub.
6. Argo CD detects the Git change.
7. Argo CD synchronizes the Dev environment.
8. QA and Production are promoted using approved image versions and manual synchronization.

Git is the source of truth for Kubernetes desired state.

## Environment Promotion

Image versions are promoted from Dev to QA and then Production.

The same immutable image tags should be used across environments.

Refer to:

`deployment/PROMOTION.md`

## Rollback and Recovery

Git-based rollback restores the previously working image versions.

Argo CD reconciles Kubernetes with the reverted Git state.

Refer to:

`deployment/ROLLBACK.md`

## Security Practices

- Do not commit `.env` files or credentials.
- Use Jenkins credentials for CI authentication.
- Use immutable image tags.
- Scan source files and container images using Trivy.
- Restrict Kubernetes network communication using NetworkPolicies.
- Use Kubernetes namespaces and resource controls for environment isolation.

## Future Enhancements

- Prometheus and Grafana monitoring.
- Alertmanager integration.
- Centralized logging with Loki.
- Distributed tracing with OpenTelemetry.
- Blue-green and canary deployments.
- Performance testing using k6.
- Infrastructure provisioning using Terraform.
- AWS EKS deployment.
- SRE SLIs, SLOs and disaster recovery.

## Project Objective

Demonstrate practical experience with Jenkins CI, Docker, Kubernetes, GitOps, Argo CD, AWS ECR, automated deployments, security scanning and production-oriented DevOps practices.
