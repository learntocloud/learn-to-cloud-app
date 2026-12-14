In the last lesson, your local app read a secret from a file
instead of hardcoding it. In the cloud, your secrets manager holds
that value. Now you need to decide who is allowed to open the
vault.

If you test with your own admin login, reading a secret always
succeeds. That tells you nothing about whether your app's identity
is scoped tightly enough.

## Create a practice secret and identity

Use a separate test secret with a fake value such as
`practice-token-01`. Do not reuse your Journal API database
password or AI key here.

1. Create a secrets store (if your provider uses one) and store one
   test secret named `secure-lab-demo`.
2. Create a dedicated workload identity named `secure-lab-reader`.
3. Grant **only** read access to that secret:

| Provider | Identity | Least-privilege permission |
| --- | --- | --- |
| Azure | Managed identity (or service principal) | `Key Vault Secrets User` on the vault or secret (RBAC enabled) |
| AWS | IAM role | `secretsmanager:GetSecretValue` scoped to the exact secret ARN |
| Google Cloud | Service account | `roles/secretmanager.secretAccessor` on the specific secret |

Do not grant `Key Vault Administrator`, `secretsmanager:*`, or
`roles/secretmanager.admin`.

## Prove both sides of least privilege

A permission check has two halves. First, confirm the identity can
do its job. Second, confirm it gets blocked when it tries to do
more.

1. **Test the allowed action.** Authenticate as `secure-lab-reader`
   (by attaching it to a test VM/container or assuming the role)
   and read `secure-lab-demo`. Confirm you get `practice-token-01`.
2. **Test the denied action.** Using the same identity, try to
   update the secret value or delete `secure-lab-demo`.

Look for an explicit denial such as `403 Forbidden`,
`AccessDeniedException`, or `PERMISSION_DENIED`.

If the read fails right after you assign the role, wait 60 seconds
and try again before changing anything. Role assignments on Azure
and Google Cloud can take a minute to propagate. Widening the role
out of impatience is how admin permissions sneak into production.

If the write or delete *succeeds*, stop and check inherited roles.
A role assigned at the subscription, account, or project level
often overrides a tighter rule on the secret itself.

## Clean up the practice resources

Delete the test secret, vault, and `secure-lab-reader` identity
when you finish.

> [!NOTE]
> Cloud secrets managers charge per secret or per vault operation,
> and deleted secrets often sit in a recovery window by default.
> On AWS Secrets Manager, pass `--force-delete-without-recovery`
> for throwaway lab secrets. On Azure Key Vault, soft delete keeps
> the vault name reserved until purged or expired.

Once your workload identity can read only what it needs, the next
question is how traffic reaches your API over the network.

## Go deeper

- [Azure RBAC Tutorial](https://learn.microsoft.com/azure/role-based-access-control/tutorial-role-assignments-user-powershell)
- [AWS IAM Workshop](https://catalog.workshops.aws/general-immersionday/basic-modules/30-iam)
- [GCP IAM Quickstart](https://docs.cloud.google.com/iam/docs/grant-role-console)
