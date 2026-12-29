# Maintainer Guide

## Azure and Terraform

Infrastructure work needs Azure CLI, GitHub CLI, and the Terraform version
selected in the
[`CI workflow`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/.github/workflows/ci.yml).
Database investigations also need `jq` and `psql`. These are not required for
ordinary application development.

Check the signed-in account and subscription before operational work:

```bash
az account show --output table
terraform version
gh auth status
```

Use the repository's
[`review-terraform` procedure](https://github.com/learntocloud/learn-to-cloud-app/blob/main/.github/skills/review-terraform/SKILL.md)
for plans and permission review. Planning does not authorize applying or changing
state. Infrastructure applies and application releases both run through
[`deploy.yml`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/.github/workflows/deploy.yml).

## Deployment

CI runs on pull requests. Pushes to `main` that change infrastructure,
application runtime files, or the deploy workflow run `deploy.yml`, one ordered
pipeline that runs a single deploy at a time:

1. Plans Terraform and applies it when there are changes.
2. Releases the API when application files (`src/`, `Dockerfile`, dependency
   manifests) differ from the commit production currently runs. It builds and
   pushes one API image, runs migrations in that image, and updates the API.
   The build fails if the installed package fails its runtime check.
3. Verifies that the latest revision runs the expected image, is healthy, and
   returns 200 from `/ready`.
4. Tags the verified image as `api:latest`. Terraform uses that tag only when
   it creates or recreates a container resource.

Each run releases the latest `main`, not just the commit that triggered it, so
a run that waited behind another deploy cannot roll production back. Tests and
documentation do not deploy.

A manual **Deploy** run redeploys the current `main`; select `force_rebuild` to
rebuild the API without cache.

After a failed deployment, fix and rerun it before shipping another release. Do
not use an old workflow run as an image-only rollback. See
[how migrations run in production](migrations.md#how-migrations-run-in-production).

## Optional Copilot tooling

The
[`skill directory`](https://github.com/learntocloud/learn-to-cloud-app/tree/main/.github/skills)
owns workflow instructions and authorization boundaries. Consult the relevant
skill rather than maintaining a second command reference here.

Install only the integrations you use, as configured in
[`.github/mcp.json`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/.github/mcp.json).
Configure Tavily and Context7 at the user level.
Browser QA uses a separate Playwright Python installation, not MCP browser
setup.

## Issue triage

Edit
[`issue-triage.md`](https://github.com/learntocloud/learn-to-cloud-app/blob/main/.github/workflows/issue-triage.md),
then compile and commit its generated `.lock.yml` alongside it. Never edit the
generated workflow by hand.

```bash
gh aw --version
gh aw compile
```

Review the generated diff, especially permissions, credential requirements,
allowed outputs, and pinned actions. Upgrade the compiler intentionally rather
than treating regenerated output as harmless formatting.
The current compiled workflow requires `COPILOT_GITHUB_TOKEN`; keep setup aligned
with the generated workflow rather than assuming a different inference mode.

Organization owners manage issue types and the Priority field under
**Organization Settings > Planning**. **Agent suggestions for issues** controls
whether suggestions apply automatically or await review. After an authorized
workflow change, use a clearly marked test issue to confirm the expected type and
Priority suggestions without comments or assignments.

## Documentation

Preserve section anchors used by alert descriptions, workflows, and agent
instructions.
