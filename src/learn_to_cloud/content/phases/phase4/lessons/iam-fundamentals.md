Every call to a cloud API, whether from a web console, a CLI, or a running
application, passes through Identity and Access Management (IAM). IAM answers
two questions in order:

1. **Authentication (AuthN):** Who are you?
2. **Authorization (AuthZ):** Are you allowed to do this action on this
   resource?

If either answer is no, the provider rejects the request before it touches your
infrastructure.

## The four building blocks of IAM

Providers name these pieces differently, but the mental model is the same on
all three clouds:

| Idea | Azure (RBAC + Entra ID) | AWS (IAM) | Google Cloud (IAM) |
| --- | --- | --- | --- |
| Who is asking | User, group, service principal, managed identity | IAM user, IAM role, Identity Center user | Google account, group, service account |
| What actions are allowed | Role definition (built-in or custom) | Policy document (JSON) | Role (collection of permissions) |
| Where it applies | Scope (management group, subscription, resource group, resource) | Resource ARN inside the policy | Resource hierarchy (org, folder, project, resource) |
| The link between them | Role assignment | Policy attached to user, group, or role | Allow policy binding (principal + role on resource) |

## Default deny and explicit deny

Cloud IAM starts from **default deny**. A new identity has zero permissions
until you grant some.

An **explicit deny** always wins over an allow. If one policy says "allow read
on all buckets" and another says "deny read on `payroll-bucket`," the request
to `payroll-bucket` is denied. That rule is what makes organization-wide
guardrails possible.

## Least privilege in practice

Least privilege means giving an identity only the actions it needs, on only the
resources it needs, for only as long as it needs them.

What that looks like in real work:

- **Do not use the root or global admin account for daily work.** Lock it
  behind MFA and keep it for account-level emergencies.
- **Turn on MFA for every human login.** A leaked password without MFA is an
  instant account takeover.
- **Prefer short-lived credentials.** SSO / Identity Center tokens expire after
  a few hours. Long-lived access keys sit on laptops until someone commits one
  to GitHub.
- **Scope permissions tightly.** Grant read access to one storage bucket or one
  resource group, not to the entire account or subscription.

> [!NOTE]
> In my experience, most people start by giving themselves or their app
> `Owner`, `AdministratorAccess`, or `Contributor` "just to get it working,"
> and never tighten it later. Start tight from the beginning. A permission
> error tells you the exact action you are missing, which is much safer than
> finding out in a breach that your app had admin rights.

## Further reading

- [Azure RBAC Overview](https://learn.microsoft.com/azure/role-based-access-control/overview)
- [Getting Started with AWS IAM](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html)
- [Google Cloud IAM Overview](https://docs.cloud.google.com/iam/docs/overview)

## Check your understanding

What is the difference between authentication and authorization? What happens
when one policy allows an action and another explicitly denies it? Why are
short-lived credentials safer than static access keys?

You are done when you can name your provider's equivalents for principal,
permission set, scope, and binding, and explain default deny and least
privilege in your own words.
