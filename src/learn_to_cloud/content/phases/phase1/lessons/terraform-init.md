Time to run Terraform for real. You will write a tiny configuration that
creates a file on your own computer, then prepare the directory with
`terraform init`. No cloud account is needed, so nothing here can cost you
money. The commands are exactly the ones you will use later against AWS, Azure,
or Google Cloud.

Complete the Install Terraform step first. Run `terraform version` to confirm
it works.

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
prepare and check. Nothing gets built until you apply, which is the next
lesson.

You are done when `~/terraform-practice` contains `main.tf`, `.terraform/`,
and `.terraform.lock.hcl`, and `terraform validate` reports that the
configuration is valid.
