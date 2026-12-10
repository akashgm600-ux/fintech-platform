
# FinTech Platform - Release Promotion

## 1. Development Deployment

1. Developer pushes application changes to main.
2. Jenkins executes CI.
3. Jenkins builds and scans backend and frontend images.
4. Jenkins pushes versioned images to Amazon ECR.
5. Jenkins updates the Dev Kustomize image tags.
6. Jenkins commits the updated manifest to GitHub.
7. Argo CD automatically synchronizes Dev.

## 2. Promote Dev to QA

1. Open deployment/kubernetes/overlays/dev/kustomization.yaml.
2. Note the backend and frontend image tags.
3. Copy both tags into deployment/kubernetes/overlays/qa/kustomization.yaml.
4. Create a GitHub Pull Request for the promotion.
5. Review and merge the promotion change into main.
6. Open the fintech-qa Application in Argo CD.
7. Review the changes and manually synchronize.
8. Perform QA testing.

## 3. Promote QA to Production

1. Confirm QA testing is successful.
2. Copy the approved backend and frontend image tags into deployment/kubernetes/overlays/prod/kustomization.yaml.
3. Create a production promotion Pull Request.
4. Review and approve the Pull Request.
5. Merge into main.
6. Open fintech-prod in Argo CD.
7. Review the changes and manually synchronize.
8. Perform production smoke testing.

## 4. Promotion Rules

- Never promote an image that has not passed CI.
- Use the same immutable image tags across environments.
- Do not use latest for environment promotions.
- QA and Production synchronization requires manual approval.
- Git remains the source of truth for deployment state.
