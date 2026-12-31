Time to run Terraform for real. You will install it, write a tiny
configuration that creates a file on your own computer, then build it, change
it, and tear it down. No cloud account is needed, so nothing here can cost you
money. The commands are exactly the ones you will use later against AWS,
Azure, or Google Cloud.

## Install Terraform

Follow the [official install guide](https://developer.hashicorp.com/terraform/install)
for your system.

> [!NOTE]
> On Windows, install Terraform inside Ubuntu on WSL, not in Windows. Follow
> the Linux steps for Ubuntu in the guide.

Open a new terminal and confirm it works:

```bash
terraform version
```

## Create a practice directory

```bash
mkdir -p ~/terraform-practice
cd ~/terraform-practice
```

Terraform treats every `.tf` file in a directory as one configuration. Keep
practice work in its own directory so it never mixes with a real project.

## Write main.tf

Open a new file named `main.tf` in your editor, for example with
`nano main.tf` or `code main.tf`. Add this configuration and save it:

```hcl
terraform {
  required_version = ">= 1.5.0"

  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "hello" {
  filename = "${path.module}/hello.txt"
  content  = "Hello from Terraform\n"
}
```

The `terraform` block says which Terraform version and which providers this
configuration needs. `~> 2.5` allows any 2.x release from 2.5 up, but not 3.0.
A major version can include breaking changes, so you opt in to those on
purpose.

The `resource` block asks the `local` provider for one file. `path.module` is
the directory that holds `main.tf`, so `hello.txt` ends up next to it.
In this lesson, `hello.txt` is your infrastructure. In the cloud, the same
kind of block creates a virtual machine or a storage bucket, and Terraform
tracks it the same way.

## Run terraform init

```bash
terraform init
ls -a
```

Terraform reads the `required_providers` block, downloads the `local` provider,
and prints `Terraform has been successfully initialized`. Two new things
appear:

| Item | What it is | Commit it? |
| --- | --- | --- |
| `.terraform/` | The downloaded provider plugins | No |
| `.terraform.lock.hcl` | The exact provider version and checksums chosen | Yes |

`.terraform/` is a local cache. Anyone can rebuild it by running
`terraform init`. The lock file is different. It makes sure your teammates and
your CI pipeline get the same provider version you tested with, instead of
whatever is newest that day.

> [!NOTE]
> `terraform init` is safe to run again. It does not create or delete any
> resources. Run it after you clone a project, add a provider, or change a
> version constraint. When some other command tells you to run init, just run
> it.

Try it now and watch it reuse the provider it already has:

```bash
terraform init
```

## Format and validate

```bash
terraform fmt
terraform validate
```

`terraform fmt` rewrites `.tf` files in the standard style: two-space indents
and lined-up equals signs. It prints the name of each file it changed, and
prints nothing if the files were already tidy. I run it before every commit.
It costs nothing, and reviewers can focus on what changed instead of spacing.

`terraform validate` checks that the configuration makes sense. It finds typos
in block names, missing arguments, and wrong value types. It does not contact
any cloud, and it does not create anything. On success it prints
`Success! The configuration is valid.`

To see it catch a mistake, change `content` to `contnt` in `main.tf` and run
`terraform validate` again. Read the error, which points at the line, then
change it back and validate once more.

Notice that `hello.txt` does not exist yet. Init, fmt, and validate only
prepare and check. Nothing gets built until you apply.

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
resource, including the file path, its content, and content hashes.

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

```pipeline
caption: What you want, what Terraform recorded, and what actually exists
blocks:
  - label: terraform plan
    columns: [location, file, value]
    lines:
      - ["Configuration", "", "Hello from Terraform"]
      - ["State", "", "(empty)"]
      - ["Real resource", "", "(does not exist)"]
    note: Nothing exists yet; the plan only previews
  - label: terraform apply
    columns: [location, file, value]
    lines:
      - ["Configuration", "", "Hello from Terraform"]
      - ["State", "", "Hello from Terraform"]
      - ["Real resource", "Hello from Terraform", ""]
    note: hello.txt exists, and state records it
  - label: Edit main.tf
    columns: [location, file, value]
    lines:
      - ["Configuration", "", "Hello again from Terraform"]
      - ["State", "", "Hello from Terraform"]
      - ["Real resource", "Hello from Terraform", ""]
    note: main.tf changed; state and hello.txt did not
  - label: terraform apply
    columns: [location, file, value]
    lines:
      - ["Configuration", "", "Hello again from Terraform"]
      - ["State", "", "Hello again from Terraform"]
      - ["Real resource", "Hello again from Terraform", ""]
    note: hello.txt is replaced to match main.tf
  - label: terraform apply
    columns: [location, file, value]
    lines:
      - ["Configuration", "", "Hello again from Terraform"]
      - ["State", "", "Hello again from Terraform"]
      - ["Real resource", "Hello again from Terraform", ""]
    note: Everything matches, so nothing changes
    kind: accent
```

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

Look back at what just happened in one small folder: `terraform validate`
caught a typo before anything ran, `terraform apply` showed `-/+` when
it had to replace `hello.txt`, a second apply printed `No changes`, and
`terraform destroy` removed the file cleanly. Every cloud deployment in
this curriculum follows that exact loop. Next, you will set up SSH so
you can connect to the virtual machines Terraform creates.
