Now that your cloud CLI is authenticated, you could create every virtual
machine and network by typing CLI commands or clicking in the console.
That works once. Doing it the same way across three environments, or
tearing it down and rebuilding it next week, breaks down fast.

**Infrastructure as code (IaC)** solves that by describing your servers,
networks, and other cloud resources in text files. A tool reads those
files and builds the resources for you. This lesson covers why teams
work this way, then the four ideas Terraform is built on: providers,
resources, blocks, and state.

## Three ways to build the same thing

Say you need a network, a virtual machine, and a storage bucket. You have three
options.

- **Clickops:** You click through the provider's web console. This is great
  for exploring and learning what a service can do. It is hard to repeat
  exactly, and nobody can review it before it happens.
- **Scripts:** You put CLI commands in a shell script. Now the steps are
  written down. But a script describes *how*, one step at a time. Run it
  twice and it may fail, or create a second copy.
- **Declarative IaC:** You describe *what* must exist. The tool compares your
  files with what is really there, and changes only what is different.

Here is a small example in HashiCorp Configuration Language (HCL). Read it as a
description, not as a list of steps:

```hcl
resource "azurerm_resource_group" "practice" {
  name     = "rg-practice"
  location = "eastus"
}
```

This block says, "a resource group with this name must exist in this
location." It does not say how to create it. That is the tool's job.

## Desired state and idempotence

Your files describe the desired state. The resources in your account are the
actual state. An IaC tool works out the difference between the two and
proposes a plan to close the gap.

That is what makes IaC idempotent. You can apply the same files many times and
get the same result. The first run creates things. A second run with no file
changes does nothing, because nothing is different.

A script cannot promise that. IaC can.

## Version control and review

IaC files are plain text, so they live in Git. That one fact gives you a lot:

- A history of every change, who made it, and why.
- Pull requests, so a teammate reviews a change before it reaches the cloud.
- A way back, by returning to an earlier version of the files.

Many teams run the IaC tool from a CI/CD pipeline. Changes to infrastructure
then go through reviewed commits, not through someone's browser.

## Drift and repeatable environments

Drift is when the real resources no longer match the files. The usual cause is
a quick fix in the console that nobody wrote down. The next time you run the
tool, it spots the difference. You either undo the manual change or update the
files to match.

The same files can also build more than one environment. Development, test,
and production can match, with small differences such as size or name passed
in as variables. You can delete a practice environment tonight and rebuild it
tomorrow in minutes. For learning, that is the part I value most: you stop
being afraid to delete things.

> [!TIP]
> Once IaC manages a resource, treat the console as read-only for it. Make
> the change in the files, so the files stay the source of truth.

## Common tools

| Tool | Works with |
| --- | --- |
| Terraform and OpenTofu | Many providers, written in HCL |
| Bicep | Azure only |
| AWS CloudFormation | AWS only, written in YAML or JSON |
| Pulumi | Many providers, written in general-purpose languages |

OpenTofu is an open-source fork of Terraform and uses the same language. Do not
worry about picking the "best" one. They all follow the same idea: describe the
desired state, review the plan, then apply it. Learn to Cloud uses Terraform
because it works with all three major cloud providers.

## Terraform providers and resources

Terraform is an infrastructure as code tool from HashiCorp. On its own, it
does not know anything about any cloud. It relies on plugins called
providers. A provider turns Terraform's requests into API calls for one
platform, such as `hashicorp/aws`, `hashicorp/azurerm`, or
`hashicorp/google`. Some providers do not touch a cloud at all.
`hashicorp/local` manages files on your own computer, which makes it perfect
for practice.

A resource is one thing a provider manages: a virtual machine, a storage
bucket, a DNS record, a local file. Each provider lists its resource types and
their arguments in the [Terraform Registry](https://registry.terraform.io/).
You will spend a lot of time in those docs. Everyone does.

## HCL blocks

You write Terraform in HashiCorp Configuration Language (HCL), in files that
end in `.tf`. A configuration is a set of blocks. Here is a small annotated
example for AWS:

```hcl
# Settings for Terraform itself: which providers to download.
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws" # Where to find the provider
      version = "~> 5.0"        # Which versions are allowed
    }
  }
}

# Settings for the provider, such as the Region to use.
provider "aws" {
  region = "us-east-1"
}

# A resource block: type "aws_s3_bucket", local name "notes".
resource "aws_s3_bucket" "notes" {
  bucket = "my-unique-practice-bucket-12345" # An argument
}
```

Each block has a type, such as `resource`. It can have labels, such as
`"aws_s3_bucket"` and `"notes"`. Inside the braces, arguments use
`name = value`. Terraform refers to this resource as `aws_s3_bucket.notes`.
Azure and Google Cloud look the same, just with their own resource types.

## The state file

Here is the part that confuses most people at first. Terraform has to remember
which real objects belong to your configuration. It writes that down in a state
file, `terraform.tfstate` by default. The state maps each address, like
`aws_s3_bucket.notes`, to the ID of a real object.

On every run, Terraform compares three things: your files, the state, and the
real world. The difference tells it what to create, change, or delete.

> [!WARNING]
> The state file can hold secrets, such as passwords and keys, in plain text.
> Do not commit it to Git. Teams usually keep state in a protected remote
> backend, such as a storage bucket with access control.

## The core workflow

| Step | Command | What it does |
| --- | --- | --- |
| Write | (your editor) | Describe the resources you want in `.tf` files |
| Init | `terraform init` | Download providers and prepare the directory |
| Plan | `terraform plan` | Show what Terraform is about to change |
| Apply | `terraform apply` | Make the changes after you confirm |
| Destroy | `terraform destroy` | Delete everything in the configuration |

You will loop through write, plan, and apply many times. If you take one
habit from this lesson, make it this one: read the plan before you
apply. The plan is your last chance to catch a mistake before it reaches
a real account. When you finish a practice environment, destroy it so it
stops costing money.

Before you install Terraform in the next lesson, pause and trace those
five workflow steps in order (`write`, `init`, `plan`, `apply`,
`destroy`). Make sure you can explain why declarative IaC is idempotent
while a shell script is not, what a provider does, and why
`terraform.tfstate` must stay out of Git.
