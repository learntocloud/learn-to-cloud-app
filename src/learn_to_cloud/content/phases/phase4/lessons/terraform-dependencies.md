In Phase 0, we used Terraform to create one file. There was not much
of a decision to make about what to create first.

Now think back to the VM you deployed in Phase 3. At some point you
had to tell your cloud provider which subnet to put it in. To create
that subnet, you needed a network. You probably worked through those
steps in order without giving it much thought.

How do we give Terraform that same information?

## Read a resource address

Terraform uses a **provider** to talk to a cloud API. The provider
defines the resource types you can use. Here is a subnet in AWS:

```hcl
resource "aws_subnet" "app" {
  vpc_id     = aws_vpc.lab.id
  cidr_block = "10.40.1.0/24"
}
```

`aws_subnet` is the resource type. `app` is the name you gave this
subnet in Terraform. Together they form the address `aws_subnet.app`.
That address does not have to match a name in your cloud console.

Look at `aws_vpc.lab.id`. AWS assigns an ID when it creates the VPC.
Terraform needs that ID to create the subnet. This reference tells
Terraform to wait for the VPC.

## Follow the references

Imagine you add a second subnet for PostgreSQL. Both subnets refer
to the same VPC.

```text
               aws_vpc.lab
               /         \
              v           v
     aws_subnet.app    aws_subnet.db
```

Terraform can create both subnets at the same time. It cannot create
either one before the VPC. When you destroy the network, Terraform
removes both subnets first.

Moving the VPC block below the subnet block does not change that
order. Neither does moving it into another `.tf` file in the same
directory. Terraform reads the references to find the dependencies.

## Use a reference instead of a copy

| Provider | Parent network | Reference in the subnet |
| --- | --- | --- |
| Azure | Virtual network | `azurerm_virtual_network.lab.name` |
| AWS | VPC | `aws_vpc.lab.id` |
| Google Cloud | VPC network | `google_compute_network.lab.id` |

If you type a network name directly into the subnet block, Terraform
only sees a string. It cannot tell that another resource in the same
configuration must create that network first.

## What does `(known after apply)` mean?

You will see this quite a bit when you read a plan. Take the AWS
example. We know exactly which VPC we want the subnet in. We even
have a name for it in our code. What we don't have is the ID that
AWS will assign it.

Terraform knows enough to plan the work. It can wait for AWS to
give it the ID.

## Go deeper

- [Azure walkthrough](https://youtu.be/HdMB2YCtVr4) and [AzureRM provider](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs)
- [AWS walkthrough](https://youtu.be/P4A62b1dkJE) and [AWS provider](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)
- [Google Cloud walkthrough](https://youtu.be/VCayKl82Lt8) and [Google provider](https://registry.terraform.io/providers/hashicorp/google/latest/docs)
