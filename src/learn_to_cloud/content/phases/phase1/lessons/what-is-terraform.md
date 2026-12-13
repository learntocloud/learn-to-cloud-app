Terraform is an infrastructure as code tool from HashiCorp. You describe
resources in files, and Terraform creates, changes, and deletes real things to
match. You will run it in the next lessons. First, it helps to know the four
ideas everything else is built on: providers, resources, blocks, and state.

## Providers and resources

Terraform on its own does not know anything about any cloud. It relies on
plugins called providers. A provider turns Terraform's requests into API calls
for one platform, such as `hashicorp/aws`, `hashicorp/azurerm`, or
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

You will loop through write, plan, and apply many times. If you take one habit
from this lesson, make it this one: read the plan before you apply. The plan is
your last chance to catch a mistake before it reaches a real account. And when
you finish a practice environment, destroy it so it stops costing money.

## Check your understanding

What does a provider do? What is the difference between a resource type and its
local name? Why does Terraform need a state file, and why must you protect it?

You are done when you can name the five steps of the Terraform workflow in
order and say what each one does.
