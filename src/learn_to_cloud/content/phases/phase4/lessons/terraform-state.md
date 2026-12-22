Say you finish the lab for the day. You open the cloud console, see
an empty subnet, and delete it. The next morning you run
`terraform state list` and there it is. Did the deletion fail?

This is why we left `parcel-app` empty. We can try it.

## Compare three records

```bash
cd ~/parcel-api/infra
terraform state list
terraform plan
```

Expect no changes. Pick the subnet address from the list. Run
`terraform state show` with that address. For example, on AWS:

```bash
terraform state show aws_subnet.app
```

Find the subnet ID. Compare it with the ID in your cloud console.

| Where you look | What you learn |
| --- | --- |
| `main.tf` | Which subnet you want. |
| Terraform state | Which cloud object Terraform last associated with that address. |
| Cloud console | Which subnet exists now. |

## Create drift

**Drift** is a change outside Terraform that makes the actual
infrastructure differ from what Terraform expects.

1. Confirm that `parcel-app` is empty. Check the ID again.
2. Delete only that lab subnet in the cloud console.
3. Run `terraform state list`. The address should still appear.
4. Run `terraform plan`. Look for `+` next to the subnet.

Both commands gave you useful information. They just answered
different questions.

`terraform state list` told you what Terraform had on record.
`terraform plan` checked with the cloud provider. The subnet was
gone, but you still had a block in `main.tf` asking for one.
So Terraform offered to put it back.

Run `terraform apply`. Approve only the expected addition. Check the
subnet again. The Terraform address stays the same. Your provider
may assign a new ID.

## What if two people run Terraform?

Imagine you both start with the same state file on your own laptops.
You add a database. Your teammate adds a cluster. Neither file has a
complete record of the infrastructure.

For a shared project, use a **remote backend**. A backend stores state.
Choose one that supports locking. A lock stops two runs from writing
the same state at the same time.

- Azure: Store state in Azure Blob Storage. The backend uses a blob lease.
- AWS: Use an S3 backend with state locking enabled.
- Google Cloud: Use a Cloud Storage backend with state locking.

Restrict access to the state. Enable encryption and version history.
State and saved plans can contain passwords even if Terraform hides
them in the terminal. Keep both out of Git. Commit `.terraform.lock.hcl`.
That file records provider versions. It does not lock the state.

## Clean up

```bash
terraform plan -destroy
terraform destroy
terraform state list
```

Review each deletion before you approve. Check that the lab network
is gone from the console. Delete `network.tfplan` from your computer.
Keep the configuration for the release check later in this phase.

Now imagine doing the opposite. You delete the state file and
leave the network alone. Your cloud provider never got a request
to delete anything. If that network had a billable resource in it,
you would still be paying for it.

## Go deeper

- [Terraform best practices](https://www.terraform-best-practices.com/)
