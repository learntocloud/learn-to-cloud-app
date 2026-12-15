Phase 5 ended with tearing down your cloud resources. Now bring
your [Journal Starter](https://github.com/learntocloud/journal-starter)
fork back online and lock it down for production.

Run your Phase 5 Terraform configuration and delivery pipeline
first. Confirm that your Journal API responds over HTTPS, your
latest `ci.yml` run on `main` is green, and the `deploy` job
recorded a `production` deployment URL.

## Explain it back

Before you start, close the lessons. Write what you learned in this
phase from memory, in your own words. Then check it with the
[verify prompt](/prompts#verify). Fix each gap with the lessons, not with
AI.

## Harden your Journal API

Apply each control from this phase to your Journal API deployment:

1. **Scope a dedicated workload identity.** Grant only secret read,
   database access, and registry pull. Remove personal credentials
   from your server and `.env` files.
2. **Move secrets to a cloud secret store.** Store `DATABASE_URL`,
   your AI API key, and other tokens in Azure Key Vault, AWS Secrets
   Manager, or GCP Secret Manager. Load them at startup, then delete
   any leftover `.env` file on the server.
3. **Verify private database isolation.** PostgreSQL has no public
   IP and accepts TCP port `5432` only from your API subnet CIDR (or
   API security group). Your laptop must fail to connect, and your
   API VM or Pod must succeed.
4. **Enforce HTTPS and send HSTS.** Plain `http://` must redirect to
   `https://` or fail to connect. HTTPS responses must send
   `Strict-Transport-Security` with a `max-age` such as `31536000`.
5. **Enable audit logging and one security alert.** Keep CloudTrail
   (AWS), Activity Log + Diagnostic Settings (Azure), or Cloud Audit
   Logs (GCP) for at least 90 days. Confirm a test action appears in
   the log. Create and test at least one security alert.
6. **Enable CodeQL advanced setup and Dependabot.** Commit
   `.github/workflows/codeql.yml` targeting `python` with `push`,
   `pull_request`, and `schedule` triggers. Confirm GitHub Actions
   is enabled on your fork and the CodeQL run on `main` is green.
   Enable Dependabot alerts and triage any Critical or High
   findings.

## Check your live endpoint before submitting

Replace `yourdomain` with the host recorded on your `production`
deployment:

```bash
curl -si https://yourdomain/version
curl -si http://yourdomain/version
```

The HTTPS request must return `200 OK` with a
`strict-transport-security` header. The HTTP request must fail to
connect or return a `301` or `308` redirect to `https://`.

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
- Secrets manager entries, vaults, and workload identities
- Flow logs, audit log exports, threat detection trials, and alerts
  that incur cost

If you grouped your resources by resource group or tags, delete the
group and verify in your billing dashboard that no paid resources
remain.
