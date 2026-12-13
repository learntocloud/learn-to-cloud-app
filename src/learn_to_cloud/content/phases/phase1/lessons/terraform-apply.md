In the last lesson you prepared a directory. Now you will use it to build
something, change it, and tear it down. This loop of plan, apply, and destroy
is most of what you do with Terraform day to day. In the cloud, only the size
of what gets built changes.

Work in `~/terraform-practice` from the Terraform init lesson.

```bash
cd ~/terraform-practice
```

## Read the plan

```bash
terraform plan
```

A plan is Terraform telling you what it would do, without doing it. It
compares `main.tf`, the state, and what really exists, then lists the
difference. Each resource gets a symbol:

| Symbol | Meaning |
| --- | --- |
| `+` | Create |
| `~` | Update in place |
| `-/+` | Destroy, then create a replacement |
| `-` | Destroy |

You should see `+ create` for `local_file.hello` and the summary
`Plan: 1 to add, 0 to change, 0 to destroy.` Some values show as
`(known after apply)`. Terraform cannot know them until the file exists.

Get used to reading the summary line first. On a real project, an unexpected
`destroy` in that line is your cue to stop and look closer.

## Apply and inspect

```bash
terraform apply
```

Terraform shows the plan again and asks you to confirm. Type `yes` and press
Enter. Any other answer cancels. When it finishes, it prints
`Apply complete! Resources: 1 added, 0 changed, 0 destroyed.`

Check the result and what Terraform recorded:

```bash
cat hello.txt
ls
terraform state list
terraform show
```

`hello.txt` now holds your text. There is also a new file, `terraform.tfstate`.
`terraform state list` prints the one address Terraform tracks,
`local_file.hello`. `terraform show` prints everything it knows about that
resource, including the file path and content hashes.

## Change it, then apply again

Edit `main.tf` and change the content to `"Hello again from Terraform\n"`.
Save the file, then run:

```bash
terraform apply
```

This time the plan shows `-/+` and says `local_file.hello must be replaced`.
The `local` provider cannot edit a file's content in place, so it deletes the
file and writes a new one. Other resources often allow `~`, an update in place.
The provider decides which, and the plan always tells you. That matters in the
cloud, where replacing a database is very different from changing a tag. Type
`yes`, then run `cat hello.txt` to see the new text.

Now run apply once more without changing anything:

```bash
terraform apply
```

Terraform reports `No changes. Your infrastructure matches the configuration.`
and does not ask you to confirm. That is idempotence. The files describe what
should exist, it already does, so there is nothing to do.

## Destroy

```bash
terraform destroy
ls
```

Terraform shows a plan in which every resource has `-`. Type `yes`. It deletes
`hello.txt` and reports `Destroy complete! Resources: 1 destroyed.` The state
file stays, now with no resources in it. Make destroy a habit when you finish
cloud practice. A forgotten resource keeps costing money while you sleep.

## Keep state out of Git

> [!WARNING]
> `terraform.tfstate` and `terraform.tfstate.backup` can hold secrets, such as
> passwords and keys, in plain text. Never commit them.

If you turn this directory into a Git repository, add a `.gitignore` first:

```bash
printf '%s\n' '.terraform/' '*.tfstate' '*.tfstate.*' > .gitignore
cat .gitignore
```

This ignores the provider cache and every state file. Keep
`.terraform.lock.hcl` and your `.tf` files tracked.

You are done when you have applied `main.tf`, changed it and applied again,
seen `No changes` on a repeat apply, destroyed the resource so `hello.txt` is
gone, and created a `.gitignore` that excludes `.terraform/` and state files.
