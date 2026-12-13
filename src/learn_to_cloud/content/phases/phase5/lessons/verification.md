Push your completed DevOps implementation to your fork and submit it below
after the workflow run finishes, while your live HTTPS app is running.

## What verification checks

- The latest run of `.github/workflows/ci.yml` must succeed on your current
  `main` commit, with exactly one successful job named `test`, `build`, and
  `deploy`. A failed, skipped, or missing job does not pass.
- The `deploy` job must record a successful `production` deployment over HTTPS,
  and `GET /version` at that environment's URL must return your current `main`
  commit.

> [!NOTE]
> Automated verification uses run and job results, the `production` deployment
> recorded by your `deploy` job, and one `GET /version` request to your live
> API. It does not read source files, commands, or logs, or use AI review.
> Implementing these practices well remains your responsibility.

> [!NOTE]
> Choose **Re-run all jobs** if you rerun a workflow. Verification reads only
> the latest attempt, so rerunning just failed jobs may leave required jobs
> missing.

## Clean up your cloud resources

After you submit your repository for hands-on verification and receive a
passing result, delete all cloud resources:

1. Kubernetes clusters
2. Container registries
3. Terraform-provisioned infrastructure (`terraform destroy`)
4. Any other billable resources

> [!TIP]
> Check your cloud console to confirm nothing is still running.
