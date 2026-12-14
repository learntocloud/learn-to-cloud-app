Phase 5 ended with tearing down your cloud resources. Now bring
your [Journal Starter](https://github.com/learntocloud/journal-starter)
fork back online and lock it down for production.

Run your Phase 5 Terraform configuration and delivery pipeline
first. Confirm that your Journal API responds over HTTPS, your
latest `ci.yml` run on `main` is green, and the `deploy` job
recorded a `production` deployment URL.

## Harden your Journal API

Apply each control from this phase to your Journal API deployment:

1. **Create a dedicated workload identity.** Give the Journal API
   its own managed identity (Azure), IAM role (AWS), or service
   account (GCP). Grant only what the app needs: read access to its
   secrets, database access, and container registry pull. Remove
   any personal credentials from your server and `.env` files.
2. **Move secrets to a cloud secrets manager.** Store
   `DATABASE_URL`, your AI API key, and any other tokens in Azure
   Key Vault, AWS Secrets Manager, or GCP Secret Manager. Update
   your app or deployment to load secrets from the vault at
   startup, then delete any leftover `.env` file on the server.
3. **Verify private database isolation.** Confirm PostgreSQL has no
   public IP attached and only accepts inbound TCP port `5432` from
   your API subnet CIDR (or API security group). Test from your
   laptop (must fail) and from your API VM or Pod (must succeed).
4. **Enforce HTTPS and send HSTS.** Ensure plain `http://` traffic
   either redirects to `https://` or fails to connect, and send a
   `Strict-Transport-Security` header such as `max-age=31536000` on
   HTTPS responses.
5. **Enable audit logging and one security alert.** Confirm
   CloudTrail (AWS), Activity Log + Diagnostic Settings (Azure), or
   Cloud Audit Logs (GCP) retains events for at least 90 days.
   Perform one action and confirm it appears in the log. Create and
   test at least one security alert (for example on firewall rule
   changes or unexpected secret reads).
6. **Enable CodeQL advanced setup and Dependabot.** Add
   `.github/workflows/codeql.yml` targeting `python` with `push`,
   `pull_request`, and `schedule` triggers. Confirm GitHub Actions
   is enabled on your fork and the CodeQL run on `main` is green.
   Enable Dependabot alerts and triage any Critical or High
   findings.

## Check your live endpoint before submitting

Run both checks against your production domain (replace
`yourdomain` with the host recorded on your `production`
deployment):

```bash
curl -si https://yourdomain/version
```

Look for `200 OK` and a `strict-transport-security` header with a
`max-age` greater than `0`.

```bash
curl -si http://yourdomain/version
```

Confirm plain HTTP either fails to connect or returns a `301` or
`308` redirect whose `Location` header starts with `https://`.

Wait for both `ci.yml` (including the `production` deployment) and
`codeql.yml` to finish on your latest `main` commit before
submitting your fork below.

## What verification checks

- The latest run of `.github/workflows/codeql.yml` on `main` must
  succeed on your current `main` commit. (CodeQL **default setup**
  commits no workflow file and will not pass; use **advanced
  setup**.)
- Your latest `main` commit must have a successful `production`
  deployment recorded by your Phase 5 `deploy` job with a public
  HTTPS URL.
- Plain `http://<your-host>/version` must either refuse the
  connection or redirect to `https://`.
- `https://<your-host>/version` must return a
  `Strict-Transport-Security` header with a `max-age` greater than
  `0`.

> [!NOTE]
> Automated verification checks your committed CodeQL workflow run
> on `main` and probes your live `production` URL for HTTPS-only
> and HSTS. It does not inspect your private cloud IAM roles,
> secrets manager, private subnet, audit logs, or alerts.
> Implementing those controls well remains your responsibility.

## Clean up your cloud resources

> [!WARNING]
> Pass Phase 6 verification first. Verification probes your live
> API, so it fails once your cloud resources are deleted.

Once Phase 6 verification passes, delete **all** cloud resources to
avoid ongoing charges. Phase 7 (Interview & Job Prep) needs no
cloud infrastructure.

- VMs, clusters, load balancers, disks, and public IPs
- Virtual networks, subnets, and security groups
- Managed databases, container registries, and AI deployments
- Secrets manager entries, vaults, and practice workload identities
- Flow logs, audit log exports, threat detection trials, and alerts
  that incur cost

If you grouped your resources by resource group or tags, delete the
group and verify in your billing dashboard that no paid resources
remain.
