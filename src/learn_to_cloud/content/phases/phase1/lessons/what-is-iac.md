Infrastructure as code (IaC) means you describe your servers, networks, and
other cloud resources in text files. A tool reads those files and builds the
resources for you. Almost every cloud team works this way, so it is worth
understanding why before you touch a tool.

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
desired state, review the plan, then apply it. The next lessons use Terraform
because it works with all three major cloud providers.

You are done when you can explain, in your own words, the difference between a
script and declarative IaC, and what desired state, idempotence, and drift
mean.
