If we wanted to practice creating a network, we could use the same
CLI commands we used in Phase 4. What I want you to practice here
is reading a plan before you let Terraform change anything.

We are going to create one network with one empty subnet. That is
small enough to account for every addition in the plan. It also
gives us a subnet we can delete later without taking down the
Journal API.

Keep this lab separate from the network that hosts your Journal API.

```bash
cd ~/parcel-api
mkdir infra
cd infra
```

Create `.gitignore` in the `infra` directory with these lines:

```text
.terraform/
*.tfstate*
*.tfplan
*.tfvars
```

Check your cloud account and budget. Pick **one** provider below.
Save that provider's configuration as `main.tf` in `infra`.

## Azure

Run `az account show`. Check the subscription name. Set
`ARM_SUBSCRIPTION_ID` in the same terminal:

```bash
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)
```

```hcl
terraform {
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
  }
}

provider "azurerm" {
  features {}
}

resource "azurerm_resource_group" "lab" {
  name     = "parcel-lab"
  location = "eastus"
}

resource "azurerm_virtual_network" "lab" {
  name                = "parcel-net"
  location            = azurerm_resource_group.lab.location
  resource_group_name = azurerm_resource_group.lab.name
  address_space       = ["10.40.0.0/16"]
}

resource "azurerm_subnet" "app" {
  name                 = "parcel-app"
  resource_group_name  = azurerm_resource_group.lab.name
  virtual_network_name = azurerm_virtual_network.lab.name
  address_prefixes     = ["10.40.1.0/24"]
}
```

## AWS

Run `aws sts get-caller-identity`. Check the account ID. Change the
region below if you use a different region for your labs.

```hcl
terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
}

provider "aws" {
  region = "us-east-1"
}

resource "aws_vpc" "lab" {
  cidr_block = "10.40.0.0/16"
  tags       = { Name = "parcel-net" }
}

resource "aws_subnet" "app" {
  vpc_id     = aws_vpc.lab.id
  cidr_block = "10.40.1.0/24"
  tags       = { Name = "parcel-app" }
}
```

## Google Cloud

Run `gcloud config get-value project`. Replace `YOUR_PROJECT_ID`
with your lab project ID. Use `gcloud auth application-default login`
to sign in for Terraform.

```hcl
terraform {
  required_providers {
    google = { source = "hashicorp/google", version = "~> 7.0" }
  }
}

provider "google" {
  project = "YOUR_PROJECT_ID"
  region  = "us-central1"
}

resource "google_compute_network" "lab" {
  name                    = "parcel-net"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "app" {
  name          = "parcel-app"
  network       = google_compute_network.lab.id
  ip_cidr_range = "10.40.1.0/24"
}
```

Google Cloud assigns the IP range to the regional subnet. The VPC
itself has no CIDR range.

## Review the plan

```bash
terraform init
terraform fmt
terraform validate
terraform plan -out=network.tfplan
```

Start at the bottom of the plan. On AWS and Google Cloud, you should
see two additions. Azure has a third. Can you find it?

The Azure configuration also creates a resource group. That accounts
for all three. Now find `parcel-app` in the plan. Check that its
range is `10.40.1.0/24`. Stop if the plan changes or deletes an
existing resource.

> [!IMPORTANT]
> `terraform apply network.tfplan` applies the saved plan without
> another approval prompt. Read the plan first.

```bash
terraform apply network.tfplan
terraform state list
```

Find `parcel-app` in the console. Confirm that it belongs to
`parcel-net`. Compare its address range with `main.tf`.

## Extend the lab

How much would you need to add to put your Phase 4 VM in this subnet?
Try writing the configuration for a small Linux VM. Reference the
subnet from the VM or its network interface. Keep SSH private.

Run `terraform plan`. Look for the subnet ID you just created.
I would stop at the plan here. We can check the reference without
paying for a VM.

Remove the extra VM configuration before the next lesson. Keep the
empty subnet for the drift exercise. If you stop here, review
`terraform plan -destroy` first. Run `terraform destroy` to clean up.
