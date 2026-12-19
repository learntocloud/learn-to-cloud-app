At the end of Phase 5, a push to `main` built your container image
and rolled it out to the cloud. The app works. Now ask a harder
question.

Suppose a bug in a Python package lets an attacker run a shell
command inside that running container. What can they reach from
there?

That answer is your **blast radius**. If the container runs with
your personal admin credentials, one bug in the API turns into full
control of your cloud account. Security starts by shrinking what a
single mistake can touch.

## Quick IAM refresher

Phase 4 covered IAM and workload identities. Keep three rules from
it in mind:

- A running app uses its own **workload identity** (managed
  identity, IAM role, or service account), never your personal
  login or a copied key.
- Each identity gets only the permissions its job needs.
- You prove a permission works and prove that anything more is
  denied.

## Map the blast radius of your Journal API

Write down each operation your API performs at runtime before you
change a single role:

| Operation | Needs access? | What to avoid |
| --- | --- | --- |
| Pull its own container image | Yes (cluster or node identity) | Push or delete access on the registry |
| Read its own runtime secrets | Yes (read-only on specific secrets) | Vault admin, write, or delete rights |
| Connect to its PostgreSQL database | Yes (app database user only) | Database superuser or account-wide admin |
| Change firewalls or IAM roles | No | Any control-plane write permission |

Now compare that table with what the identity actually has. Look
for shortcuts such as `Contributor`, `Key Vault Administrator`, or
`secretsmanager:*` on `*` that you granted to get a deployment
working.

| Provider | Secret-read role to look for |
| --- | --- |
| Azure | `Key Vault Secrets User` on one vault or secret, with Azure RBAC (not legacy access policies) |
| AWS | `secretsmanager:GetSecretValue` on one secret ARN, with no `Resource: "*"` |
| Google Cloud | `roles/secretmanager.secretAccessor` on one secret, not the whole project |

## Check what an attacker would try next

Phase 4 proved that a read-only identity can read and cannot write.
An attacker goes further. Test your Journal API identity for these
three gaps:

1. **Inherited roles.** Try to update or delete one of the API's
   secrets as that identity. If it *succeeds*, look above the
   resource. A role assigned at the subscription, account, or
   project level stacks with the tighter rule on the secret itself.
2. **Control-plane write access.** List who can edit permissions.
   An identity with `Owner`, `User Access Administrator`, or `iam:*`
   on a resource group, project, or account can grant itself a
   secret-read role later, even if it has no secret-read role today.
3. **Impatient widening.** If a read fails right after you assign a
   role, wait 60 seconds and try again. Role assignments on Azure
   and Google Cloud take a minute to propagate. Widening the role
   out of impatience is how admin permissions sneak into
   production.

Look for an explicit denial such as `403 Forbidden`,
`AccessDeniedException`, or `PERMISSION_DENIED` on every action the
API does not need.

Before you move to the next lesson, list every credential your
Phase 5 deployment uses: the database password, any AI API key,
registry access, and cloud deploy access. Notice which ones are
still static strings in a file or environment variable. Next, we
will move those secrets into a managed secret store.

## Go deeper

- [Secure access to resources with Azure identity and access management best practices](https://learn.microsoft.com/azure/security/fundamentals/identity-management-best-practices)
- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [Secure IAM in Google Cloud](https://docs.cloud.google.com/iam/docs/using-iam-securely)
