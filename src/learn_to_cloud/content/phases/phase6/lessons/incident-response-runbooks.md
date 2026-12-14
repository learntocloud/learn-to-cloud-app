It is 2 AM and your security alert fires: an API key or database
password was committed to a public branch.

What is the first mistake most people make under stress? They spend
twenty minutes trying to delete the commit or rewrite Git history
while the leaked key is still active. Automated scanners scrape
public commits within seconds. Removing a line from Git does not
revoke a credential.

An **incident response runbook** takes guesswork out of those
first ten minutes. You write down the exact order of steps while
you are calm, so you do not have to invent them during an outage.

## Order matters when a secret leaks

A credential-leak runbook should follow five steps in order:

1. **Rotate and revoke first.** Create a new key or password in
   your secrets manager or provider console, update your app to use
   it, and disable or delete the leaked credential immediately.
2. **Prove the old credential is dead.** Attempt a login or API
   call with the old value and confirm it fails. Do not assume a
   rotation took effect until you test it.
3. **Audit for unauthorized access.** Check your cloud audit logs,
   vault access logs, and database or API logs from the moment the
   secret was exposed until it was revoked. Look for unfamiliar IPs,
   newly created IAM users or keys, and unexpected data reads.
4. **Notify stakeholders.** Tell your team (and affected users, if
   data could have been accessed) what leaked, when it was revoked,
   and what your log review found.
5. **Clean up and prevent a repeat.** Remove the secret from Git
   history if needed, check `.gitignore`, and enable GitHub secret
   scanning and push protection on the repository.

## Write a runbook you can actually follow

Create a runbook in your practice directory:

```bash
mkdir -p ~/secure-lab/runbooks
```

Save a draft as `~/secure-lab/runbooks/leaked-credentials.md` that
answers every question below with exact names, URLs, and commands
rather than vague reminders:

```markdown
# Runbook: Leaked Credentials

## Trigger
A database password, cloud key, or third-party API key was exposed
in Git, logs, or an untrusted host.

## 1. Contain and rotate (Target: within 15 minutes)
- Vault name / console link: <fill in>
- Rotate the secret in the provider console or CLI:
  `<exact rotation command>`
- Trigger a rollout so running Pods load the new version:
  `<exact rollout or restart command>`
- Disable or revoke the leaked credential version.

## 2. Verify revocation
- Confirm the app is healthy with the new secret (`GET /health`).
- Confirm the old secret is rejected.

## 3. Check for unauthorized use
- Time window: from first exposure (UTC) to revocation (UTC).
- Audit log query (CloudTrail / Activity Log / Cloud Audit Logs):
  `<exact query or console filter>`
- Check for newly created identities, keys, or firewall changes.

## 4. Communicate
- Primary contact / owner: <fill in>
- Escalation channel: <fill in>

## 5. Follow-up
- Scrub the secret from Git history if committed.
- Record root cause and one preventive fix.
```

## Run a five-minute tabletop check

Read your runbook from top to bottom as if you were tired and in a
hurry. Ask two questions:

- Does every command name the actual vault, cluster, or log query
  instead of saying "rotate the key"?
- Could a teammate who did not build the app follow Step 1 without
  calling you?

If a step makes you stop and search the cloud console, tighten
that step now. You can clean up `~/secure-lab` when you finish
practicing.

You now have every piece needed to harden your real deployment. In
the hands-on verification next, you will bring these controls
together on your Journal API.

## Go deeper

- [Incident Response Runbooks (Rootly)](https://rootly.com/incident-response/runbooks)
