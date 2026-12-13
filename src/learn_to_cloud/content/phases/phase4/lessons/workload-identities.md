Humans sign in with a browser and MFA. Your Journal API running on a Linux VM
cannot click an MFA prompt. So how does a running server prove who it is when
it calls a cloud AI service, reads a secret from a vault, or writes to storage?

The bad answer is static access keys pasted into `.env`. The good answer is a
**workload identity**.

## Why static keys are a liability

Static cloud keys (like an AWS access key pair, an Azure client secret, or a
Google Cloud service account JSON key file) have three problems:

- **They do not expire on their own.** If a key leaks in a log, a screenshot,
  or a commit, it works until someone notices and revokes it.
- **Rotation hurts.** Replacing a key means updating every server that holds it
  without causing downtime, so teams put it off for years.
- **They copy easily.** Anyone who can read the file can take it off the server
  and run it from their own laptop.

## How workload identities work

Instead of handing a secret to the VM, you attach an identity directly to the
cloud resource. When your code asks the provider's SDK for credentials, the SDK
calls a local **instance metadata service** that is only reachable from inside
that VM (`169.254.169.254`).

```text
Your app on the VM
   |
   |  1. "Give me a token for my attached identity"
   v
Instance Metadata Service (169.254.169.254, local to this VM only)
   |
   |  2. Returns a short-lived token (rotates automatically)
   v
Cloud API (Storage, Key Vault / Secrets Manager, AI service)
```

No key file sits on disk. No secret goes into Git. The provider rotates the
token automatically every few minutes or hours.

## What each cloud calls it

| Provider | Resource name | How you attach it | Official docs |
| --- | --- | --- | --- |
| Azure | **Managed Identity** (system-assigned or user-assigned) | Enable on the VM or App Service, then assign RBAC roles to it | [Azure Managed Identities](https://learn.microsoft.com/entra/identity/managed-identities-azure-resources/overview) |
| AWS | **IAM Role** (via an instance profile) | Attach the role to the EC2 instance or ECS task | [IAM Roles for AWS Services](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_common-scenarios_services.html) |
| Google Cloud | **Service Account** | Attach a dedicated service account to the Compute Engine VM or Cloud Run service | [GCP Service Accounts](https://docs.cloud.google.com/iam/docs/service-account-overview) |

> [!TIP]
> Give each workload its own identity instead of sharing one default service
> account across your whole project. In Google Cloud, for example, the default
> Compute Engine service account often has broad Editor permissions. Create a
> dedicated service account with only the roles your API needs.

## When you still need a secret

Workload identities cover calls to your own cloud provider's services (for
example, an EC2 instance calling Bedrock, or an Azure VM reading Key Vault).
If your Journal API calls an outside API like OpenAI, or connects to PostgreSQL
with a database password, you still need a secret. In that case, use the
workload identity to fetch that secret from your cloud's secret store at
startup, or keep it in a protected environment file on the server, never in
source control.

## Check your understanding

Why is a workload identity safer than a static key in `.env`? How does code
inside a VM obtain a token without a key file on disk? When would your Journal
API still need a password or API key?

You are done when you can name your provider's workload identity feature and
explain how a VM authenticates to another cloud service without storing static
credentials.
