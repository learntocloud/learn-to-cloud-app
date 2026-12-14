---
name: ship-it
description: Validate, commit, push, and open a pull request, then monitor and debug deployment after an explicitly authorized merge. Use for "ship it", "commit and deploy", "push and deploy", "land this", or failed deploy.yml, Terraform, migration-job, or Azure authorization runs.
---

# Ship It

Deliver the current task as one PR to `main`. Do not absorb unrelated worktree
changes.

## Deliver

1. Never commit on `main`. Stage only files that belong to the task.
2. Run `uv run poe check`. If its `change-scope` hook rejects mixed
   infrastructure and runtime changes, ship the infrastructure PR first. Ship
   the application PR only after that PR merges and its `deploy.yml` run
   succeeds.
3. Commit with a conventional message. Push without force. If histories
   diverge, stop. Do not rebase or rewrite history automatically.
4. Open a PR to `main` and watch its checks.

Merging is a separate action and needs explicit user intent. If authorized,
squash merge and respect branch protection.

## Monitor deployment

Deployment runs only after deploy-relevant changes merge to `main`. Find the
`deploy.yml` push run for the merge SHA and watch it with
`gh run watch --exit-status`. A newer run can replace it and release the newer
`main` instead. After success, verify `/health` and `/ready`. A tests, skills,
or docs-only merge may correctly trigger no deployment.

## Debug a failed deployment

Run `gh run view <id> --log-failed`. Diagnose from the failed step before you
change code or infrastructure.

- **Terraform lock:** identify the lock owner and active workflows. Never force
  unlock until the user confirms the lock is stale and authorizes the exact
  lock ID.
- **Azure/OIDC authorization:** check repository variables and secrets, the
  federated credential subject, Azure RBAC, and Microsoft Graph permissions.
- **Drift or not found:** compare configuration, state, and Azure. Do not
  refresh, import, or recreate resources speculatively.
- **Migration job:** inspect the Container Apps Job execution and logs. Check
  the image, command, managed identity, PostgreSQL role mapping, and
  environment.
- **Tests or static checks:** reproduce the failing command locally and fix the
  root cause.
- **Quota or platform failure:** confirm Azure resource health and quota
  evidence before you recommend a capacity or SKU change.

Ship a real fix through a new PR and monitor the new run. Rerun unchanged code
only for a demonstrated transient failure. Never apply Terraform, mutate state,
or change production access during diagnosis without explicit confirmation.
Never bypass a failed quality gate.
