
#!/usr/bin/env bash

set -euo pipefail

# Locate repository root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "Starting FinTech GitOps bootstrap..."

# Ensure deployment targets the correct cluster
CURRENT_CONTEXT="$(kubectl config current-context)"

if [[ "$CURRENT_CONTEXT" != "fintech-gitops" ]]; then
    echo "ERROR: Expected fintech-gitops context."
    echo "Current context: $CURRENT_CONTEXT"
    exit 1
fi

# Ensure Argo CD namespace exists
kubectl get namespace argocd

# Ensure Argo CD CRDs are installed
kubectl get crd applications.argoproj.io

# Create AppProject first
echo "Applying FinTech AppProject..."

kubectl apply \
    -f "$REPO_ROOT/deployment/argocd/projects/fintech-project.yaml"

# Create Root Application
echo "Applying FinTech Root Application..."

kubectl apply \
    -f "$REPO_ROOT/deployment/argocd/root/fintech-root.yaml"

echo "GitOps bootstrap completed successfully."
