In Phase 4, you gave us a URL and we used it to create a journal
entry. You could give us that same URL today and the API might
still work perfectly. How would we know if it was running the code
you pushed this morning?

That is the question behind this project. Go back to your fork of
[Journal Starter](https://github.com/learntocloud/journal-starter).
Use what you learned with the parcel API to release a change to
your Journal API with a push to `main`.

## Build the release

1. Package the Journal API in a Docker image. Install the locked
   dependencies. Keep credentials out of the image. Run the API on
   port `8000`. Test it locally.
2. Use Terraform to create a container registry, a managed Kubernetes
   cluster, and a private managed PostgreSQL database. Protect the
   state. Initialize the database schema. Allow the cluster to pull
   the image and the API to reach the database.
3. Write a Deployment and a Service. Configure health probes. Supply
   settings at runtime. Expose the API through an Ingress with a
   trusted TLS certificate.
4. Extend `.github/workflows/ci.yml`. Keep the starter checks.
   Use short-lived cloud access. Make a failed rollout fail the job.
5. Instrument the API with OpenTelemetry. Add a custom span and a
   metric. Follow one request from a trace to its logs. Check the
   results in your cloud dashboard. Set an alert for a problem
   that affects users.

> [!WARNING]
> The starter has no user authentication. Use test data only.
> Restrict access to the journal and AI routes. Only `GET /version`
> needs public access for Phase 5 verification.

## Follow one commit

We need to follow the same commit through three jobs. Use the job
names below for both the ID and the display name. Do not use
matrix suffixes.

| Job | Depends on | What it must do |
| --- | --- | --- |
| `test` | | Run lint checks and tests with PostgreSQL. |
| `build` | `needs: test` | Publish an image tagged with the full commit SHA. |
| `deploy` | `needs: build` | Deploy that image to Kubernetes. Wait for the rollout to finish. |

Set the `deploy` job's environment name to `production`. Set its
`url` to your public HTTPS API base URL. GitHub uses this environment
to record the deployment.

Add `GET /version` to your API. Have it report the commit you built
the image from. If you ask GitHub for the latest commit instead,
you can get the right answer from an old Pod. That is exactly
the problem we want to catch.

Request `GET /version` at your production URL. Compare the response
with the current `main` commit.

```output
{"commit": "<full commit SHA>"}
```

In your README, explain how to deploy the app. Include the steps
you would take to investigate a failed release.

One detail that is easy to miss: if you commit the README after
you check `/version`, you now have a new commit on `main`. Wait
for that release to finish. Submit your fork below while the app
is running.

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

After verification passes, remove the Ingress and any Services that
created load balancers. Review `terraform plan -destroy` in your
project directory. Run `terraform destroy` for the project resources.
Check the console for leftover clusters, registries, databases,
disks, public IPs, and monitoring charges.
