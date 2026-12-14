Now build the two-tier network you planned and inspect every resource with your
cloud CLI. You will create the virtual network, an app subnet, a private
database subnet, and least-privilege firewall rules with **no public SSH**.

> [!TIP]
> Keep this network around for the next lesson (`Connect privately to a VM and
> verify traffic paths`). You will delete everything together at the end of
> that lesson, or keep it if you are moving straight into the database tier.
> Empty VNets, VPCs, subnets, and firewall rules are free.

Pick one provider and use its section. You can ignore the other two.

## Azure

Create a resource group, a VNet (`10.10.0.0/16`) with two subnets, and two NSGs:
one for the app tier (allows `443` from the internet, no `22`) and one for
the database tier (allows `5432` only from `10.10.1.0/24`):

```bash
RG=rg-ltc-net
LOC=eastus

az group create --name "$RG" --location "$LOC" --tags project=ltc-phase4

az network nsg create --resource-group "$RG" --name nsg-app
az network nsg rule create \
  --resource-group "$RG" --nsg-name nsg-app \
  --name allow-https --priority 100 \
  --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes Internet --destination-port-ranges 443

az network nsg create --resource-group "$RG" --name nsg-db
az network nsg rule create \
  --resource-group "$RG" --nsg-name nsg-db \
  --name allow-pg-from-app --priority 100 \
  --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes 10.10.1.0/24 --destination-port-ranges 5432

az network vnet create \
  --resource-group "$RG" --name vnet-ltc \
  --address-prefixes 10.10.0.0/16 \
  --subnet-name snet-app --subnet-prefixes 10.10.1.0/24 \
  --network-security-group nsg-app

az network vnet subnet create \
  --resource-group "$RG" --vnet-name vnet-ltc \
  --name snet-db --address-prefixes 10.10.2.0/24 \
  --network-security-group nsg-db
```

Inspect what you built:

```bash
az network vnet subnet list --resource-group "$RG" --vnet-name vnet-ltc \
  --query "[].{Name:name, Prefix:addressPrefix, NSG:networkSecurityGroup.id}" -o table

az network nsg rule list --resource-group "$RG" --nsg-name nsg-db \
  --query "[].{Name:name, Priority:priority, Source:sourceAddressPrefix, Port:destinationPortRange, Access:access}" -o table
```

Further reading:
[Azure CLI VNet commands](https://learn.microsoft.com/cli/azure/network/vnet).

## AWS

Create a VPC (`10.10.0.0/16`), an internet gateway, a public app subnet, two
private DB subnets (in two AZs so RDS can use them later), route tables, and
two security groups where the DB security group references the app security
group directly:

```bash
REGION=us-east-1
VPC_ID=$(aws ec2 create-vpc --region "$REGION" --cidr-block 10.10.0.0/16 \
  --tag-specifications 'ResourceType=vpc,Tags=[{Key=Name,Value=ltc-vpc},{Key=project,Value=ltc-phase4}]' \
  --query 'Vpc.VpcId' --output text)

aws ec2 modify-vpc-attribute --region "$REGION" --vpc-id "$VPC_ID" --enable-dns-hostnames '{"Value":true}'

IGW_ID=$(aws ec2 create-internet-gateway --region "$REGION" --query 'InternetGateway.InternetGatewayId' --output text)
aws ec2 attach-internet-gateway --region "$REGION" --vpc-id "$VPC_ID" --internet-gateway-id "$IGW_ID"

APP_SUBNET=$(aws ec2 create-subnet --region "$REGION" --vpc-id "$VPC_ID" \
  --cidr-block 10.10.1.0/24 --availability-zone "${REGION}a" \
  --tag-specifications 'ResourceType=subnet,Tags=[{Key=Name,Value=ltc-app}]' \
  --query 'Subnet.SubnetId' --output text)

DB_SUBNET_A=$(aws ec2 create-subnet --region "$REGION" --vpc-id "$VPC_ID" \
  --cidr-block 10.10.2.0/24 --availability-zone "${REGION}a" \
  --tag-specifications 'ResourceType=subnet,Tags=[{Key=Name,Value=ltc-db-a}]' \
  --query 'Subnet.SubnetId' --output text)

DB_SUBNET_B=$(aws ec2 create-subnet --region "$REGION" --vpc-id "$VPC_ID" \
  --cidr-block 10.10.3.0/24 --availability-zone "${REGION}b" \
  --tag-specifications 'ResourceType=subnet,Tags=[{Key=Name,Value=ltc-db-b}]' \
  --query 'Subnet.SubnetId' --output text)

PUB_RT=$(aws ec2 create-route-table --region "$REGION" --vpc-id "$VPC_ID" --query 'RouteTable.RouteTableId' --output text)
aws ec2 create-route --region "$REGION" --route-table-id "$PUB_RT" --destination-cidr-block 0.0.0.0/0 --gateway-id "$IGW_ID"
aws ec2 associate-route-table --region "$REGION" --route-table-id "$PUB_RT" --subnet-id "$APP_SUBNET"

APP_SG=$(aws ec2 create-security-group --region "$REGION" --vpc-id "$VPC_ID" \
  --group-name ltc-app-sg --description "Journal API tier" --query 'GroupId' --output text)
aws ec2 authorize-security-group-ingress --region "$REGION" --group-id "$APP_SG" \
  --protocol tcp --port 443 --cidr 0.0.0.0/0

DB_SG=$(aws ec2 create-security-group --region "$REGION" --vpc-id "$VPC_ID" \
  --group-name ltc-db-sg --description "Private PostgreSQL tier" --query 'GroupId' --output text)
aws ec2 authorize-security-group-ingress --region "$REGION" --group-id "$DB_SG" \
  --protocol tcp --port 5432 --source-group "$APP_SG"
```

Inspect what you built:

```bash
aws ec2 describe-subnets --region "$REGION" --filters "Name=vpc-id,Values=$VPC_ID" \
  --query 'Subnets[].{Id:SubnetId,Cidr:CidrBlock,AZ:AvailabilityZone,Name:Tags[?Key==`Name`]|[0].Value}' -o table

aws ec2 describe-security-groups --region "$REGION" --group-ids "$APP_SG" "$DB_SG" \
  --query 'SecurityGroups[].{Name:GroupName,Id:GroupId,Ingress:IpPermissions}'
```

Save `VPC_ID`, `APP_SUBNET`, `DB_SUBNET_A`, `DB_SUBNET_B`, `APP_SG`, and `DB_SG`
in a note for the next lesson.

Further reading:
[AWS CLI describe-vpcs](https://docs.aws.amazon.com/cli/latest/reference/ec2/describe-vpcs.html).

## Google Cloud

Create a custom-mode VPC network (so Google Cloud does not auto-create subnets
in every region), two subnets, and least-privilege firewall rules using network
tags:

```bash
REGION=us-central1

gcloud compute networks create ltc-vpc --subnet-mode=custom

gcloud compute networks subnets create ltc-app \
  --network=ltc-vpc --region="$REGION" --range=10.10.1.0/24

gcloud compute networks subnets create ltc-db \
  --network=ltc-vpc --region="$REGION" --range=10.10.2.0/24 \
  --enable-private-ip-google-access

gcloud compute firewall-rules create ltc-allow-https \
  --network=ltc-vpc --direction=INGRESS --action=ALLOW \
  --rules=tcp:443 --source-ranges=0.0.0.0/0 --target-tags=ltc-app

gcloud compute firewall-rules create ltc-allow-pg-from-app \
  --network=ltc-vpc --direction=INGRESS --action=ALLOW \
  --rules=tcp:5432 --source-tags=ltc-app --target-tags=ltc-db
```

Inspect what you built:

```bash
gcloud compute networks subnets list --filter="network:ltc-vpc" \
  --format="table(name,region.basename(),ipCidrRange)"

gcloud compute firewall-rules list --filter="network:ltc-vpc" \
  --format="table(name,direction,sourceRanges,sourceTags,targetTags,allowed)"
```

Further reading:
[gcloud compute networks](https://cloud.google.com/sdk/gcloud/reference/compute/networks).

Double-check your CLI output to confirm the app subnet, private database
subnet, and firewall rules are in place with no port `22` rule open to
`0.0.0.0/0`. Next, launch a test VM inside this network, connect to it
privately without public SSH, and verify the allowed and blocked paths.
