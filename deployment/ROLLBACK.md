
# FinTech Platform - GitOps Rollback and Recovery

## 1. Rollback Strategy

Git is the source of truth for Kubernetes deployments.

We use Git-based rollback rather than manually changing Kubernetes Deployments.

Rollback restores the previously working backend and frontend image tags.

## 2. Development Rollback

1. Open the Dev Kustomize manifest:

   deployment/kubernetes/overlays/dev/kustomization.yaml

2. Identify the currently deployed backend and frontend image tags.

3. Find the previously successful image tags from Git history.

4. Replace the current image tags with the previous known-good tags.

5. Commit the rollback change to Git.

6. Push the change to GitHub.

7. Argo CD detects the updated manifest.

8. Argo CD automatically synchronizes the Dev environment.

9. Confirm that the previous application version is running.

## 3. QA Rollback

1. Open:

   deployment/kubernetes/overlays/qa/kustomization.yaml

2. Restore the previously approved backend and frontend image tags.

3. Commit and push the rollback change.

4. Open the fintech-qa Application in Argo CD.

5. Review the Git changes.

6. Manually synchronize the application.

7. Confirm application health.

## 4. Production Rollback

1. Open:

   deployment/kubernetes/overlays/prod/kustomization.yaml

2. Restore the previously approved backend and frontend image tags.

3. Create a production rollback Pull Request.

4. Review and approve the Pull Request.

5. Merge the rollback change into main.

6. Open the fintech-prod Application in Argo CD.

7. Review and manually synchronize.

8. Confirm application health.

## 5. Git-Based Rollback Commands


# View GitOps deployment history
git log --oneline -- deployment/kubernetes/overlays/dev/kustomization.yaml

# Inspect a previous deployment commit
git show <commit-id>

# Prepare rollback without committing immediately
git revert --no-commit <commit-id>

# Review the staged rollback
git diff --cached

# Commit the rollback
git commit -m "revert(gitops): rollback deployment"

# Push when ready
git push origin main


## 6. Recovery Principles

- Always use immutable image tags.
- Never rely on the latest tag for rollback.
- Keep previously deployed ECR images available.
- Restore both frontend and backend versions when needed.
- Use Git as the source of truth.
- Allow Argo CD to reconcile the cluster with Git.
- QA and Production require manual synchronization.
- Document the incident and rollback commit.

## 7. Important

Do not use kubectl rollout undo as the normal rollback mechanism.

A direct Kubernetes rollback can be overwritten by Argo CD reconciliation.

Perform rollback through Git so that the desired state remains consistent.
