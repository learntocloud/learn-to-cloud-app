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

## Separate humans from workloads

Your personal cloud login exists so you can inspect resources,
manage billing, and run Terraform. A running API does not need any
of those permissions.

Give every service its own **workload identity** instead of copying
your own keys onto a server or into a container.

| Provider | Workload identity | Example secret-read role |
| --- | --- | --- |
| Azure | Managed identity (or service principal) | `Key Vault Secrets User` |
| AWS | IAM role | Policy allowing `secretsmanager:GetSecretValue` on one secret ARN |
| Google Cloud | Service account | `roles/secretmanager.secretAccessor` on one secret |

Workload identities issue short-lived tokens automatically. There
is no long-lived password sitting on disk waiting to be copied.

## Scope permissions to the exact job

"Least privilege" is easy to say and easy to get wrong. A common
shortcut is granting `Contributor`, `Key Vault Administrator`, or
`secretsmanager:*` on `*` just to get a deployment working.

Write down the exact operations your API performs at runtime before
you assign a single role:

| Operation | Needs access? | What to avoid |
| --- | --- | --- |
| Pull its own container image | Yes (cluster or node identity) | Push or delete access on the registry |
| Read its own runtime secrets | Yes (read-only on specific secrets) | Vault admin, write, or delete rights |
| Connect to its PostgreSQL database | Yes (app database user only) | Database superuser or account-wide admin |
| Change firewalls or IAM roles | No | Any control-plane write permission |

On Azure Key Vault, use **Azure RBAC** instead of legacy vault
access policies. RBAC lets you grant `Key Vault Secrets User` on a
single vault or secret without handing over `Key Vault
Administrator`. On AWS, avoid wildcards like `Resource: "*"` in
your IAM policy. On Google Cloud, bind roles on the specific secret
or resource rather than the whole project whenever you can.

## Check the control plane too

Permissions are not only about what the app can read. Watch who can
edit permissions. An identity with `Contributor` or `iam:*` on a
resource group or account can grant itself access to secrets later,
even if it has no direct secret-read role today.

Before you move to the next lesson, list every credential your
Phase 5 deployment uses: the database password, any AI API key,
registry access, and cloud deploy access. Notice which ones are
still static strings in a file or environment variable. Next, we
will get those secrets out of `.env` files.

## Go deeper

- [Secure access to resources with Azure identity and access management best practices](https://learn.microsoft.com/azure/security/fundamentals/identity-management-best-practices)
- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [Secure IAM in Google Cloud](https://docs.cloud.google.com/iam/docs/using-iam-securely)
