
#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "Starting FinTech GitOps validation..."

if ! command -v kubectl >/dev/null 2>&1; then
    echo "ERROR: kubectl is not installed."
    exit 1
fi

validate_kustomization() {
    local name="$1"
    local path="$2"

    echo ""
    echo "Validating: $name"

    if kubectl kustomize "$REPO_ROOT/$path" > /dev/null; then
        echo "SUCCESS: $name"
    else
        echo "FAILED: $name"
        exit 1
    fi
}

# Validate Argo CD child applications
validate_kustomization \
    "Argo CD Applications" \
    "deployment/argocd/applications"

# Validate Kubernetes environments
validate_kustomization \
    "Development Environment" \
    "deployment/kubernetes/overlays/dev"

validate_kustomization \
    "QA Environment" \
    "deployment/kubernetes/overlays/qa"

validate_kustomization \
    "Production Environment" \
    "deployment/kubernetes/overlays/prod"

echo ""
echo "===================================="
echo "All GitOps Kustomize builds passed."
echo "===================================="
