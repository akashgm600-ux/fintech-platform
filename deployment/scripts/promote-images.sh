
#!/usr/bin/env bash

set -euo pipefail

# Usage:
# bash deployment/scripts/promote-images.sh qa
# bash deployment/scripts/promote-images.sh prod

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 <qa|prod>"
    exit 1
fi

TARGET_ENV="$1"

if [[ "$TARGET_ENV" != "qa" && "$TARGET_ENV" != "prod" ]]; then
    echo "ERROR: Target must be qa or prod."
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

DEV_FILE="$REPO_ROOT/deployment/kubernetes/overlays/dev/kustomization.yaml"
QA_FILE="$REPO_ROOT/deployment/kubernetes/overlays/qa/kustomization.yaml"
TARGET_FILE="$REPO_ROOT/deployment/kubernetes/overlays/$TARGET_ENV/kustomization.yaml"

# QA receives the version from Dev.
# Production receives the version already promoted to QA.
if [[ "$TARGET_ENV" == "qa" ]]; then
    SOURCE_FILE="$DEV_FILE"
    SOURCE_ENV="dev"
else
    SOURCE_FILE="$QA_FILE"
    SOURCE_ENV="qa"
fi

if [[ ! -f "$SOURCE_FILE" || ! -f "$TARGET_FILE" ]]; then
    echo "ERROR: Source or target Kustomization file not found."
    exit 1
fi

extract_tag() {
    local image_name="$1"
    local file="$2"

    awk -v image="$image_name" '
        $1 == "-" && $2 == "name:" && $3 == image {
            found=1
            next
        }
        found && $1 == "newTag:" {
            print $2
            exit
        }
    ' "$file"
}

BACKEND_TAG="$(extract_tag fintech-backend "$SOURCE_FILE")"
FRONTEND_TAG="$(extract_tag fintech-frontend "$SOURCE_FILE")"

if [[ ! "$BACKEND_TAG" =~ ^backend-[0-9a-f]{12}$ ]]; then
    echo "ERROR: Invalid backend tag: $BACKEND_TAG"
    exit 1
fi

if [[ ! "$FRONTEND_TAG" =~ ^frontend-[0-9a-f]{12}$ ]]; then
    echo "ERROR: Invalid frontend tag: $FRONTEND_TAG"
    exit 1
fi

sed -i -E \
    "/name: fintech-backend/,/newTag:/ s|(newTag: ).*|\1$BACKEND_TAG|" \
    "$TARGET_FILE"

sed -i -E \
    "/name: fintech-frontend/,/newTag:/ s|(newTag: ).*|\1$FRONTEND_TAG|" \
    "$TARGET_FILE"

echo "Image promotion prepared successfully."
echo "Source environment: $SOURCE_ENV"
echo "Target environment: $TARGET_ENV"
echo "Backend image: $BACKEND_TAG"
echo "Frontend image: $FRONTEND_TAG"
echo ""
echo "Review the changes and create a promotion Pull Request."
