Clicking through a web console is fine once. Real cloud work happens in the CLI
and in IaC, because you can inspect every setting, repeat it, and tear it down
cleanly. In this lesson you will launch a small Linux VM from the terminal,
record its details, check that it is healthy, and delete every piece of it when
you finish.

Pick one provider and use its section. You can ignore the other two.

## What to record on every VM you launch

Every time you create a VM, write down six facts:

- **Region** (and Availability Zone)
- **Image** (for example, Ubuntu 24.04 LTS)
- **Size**
- **OS disk**
- **IP configuration**
- **Tags or labels** (for example, `project=ltc-phase4`)

Tags and labels are not decoration. They let you filter your billing dashboard
later and prove which resources belong to which experiment.

## Azure

Create a dedicated resource group first. Deleting the resource group at the end
removes the VM, disk, NIC, NSG, and public IP in one command, which is why
Azure resource groups are great for practice.

```bash
az group create \
  --name rg-ltc-vm-practice \
  --location eastus \
  --tags project=ltc-phase4

az vm create \
  --resource-group rg-ltc-vm-practice \
  --name vm-ltc-practice \
  --image Ubuntu2404 \
  --size Standard_B1s \
  --admin-username azureuser \
  --generate-ssh-keys \
  --tags project=ltc-phase4
```

Inspect the running VM and its power state:

```bash
az vm show \
  --resource-group rg-ltc-vm-practice \
  --name vm-ltc-practice \
  --show-details \
  --query "{name:name, size:hardwareProfile.vmSize, state:powerState, publicIp:publicIps, privateIp:privateIps}" \
  --output table
```

```output
Name             Size          State       PublicIp       PrivateIp
---------------  ------------  ----------  -------------  ---------
vm-ltc-practice  Standard_B1s  VM running  203.0.113.10   10.0.0.4
```

When you have inspected it, delete the entire resource group and verify nothing
remains:

```bash
az group delete --name rg-ltc-vm-practice --yes --no-wait
az resource list --resource-group rg-ltc-vm-practice --output table
```

Wait a minute and re-run `az group exists --name rg-ltc-vm-practice` until it
prints `false`.

Further reading:
[Create a Linux VM with Azure CLI](https://learn.microsoft.com/azure/virtual-machines/linux/quick-create-cli).

## AWS

Look up the latest Ubuntu 24.04 AMI in your region, then launch a `t3.micro`
with a tag so you can find it easily.

```bash
REGION=us-east-1
AMI_ID=$(aws ssm get-parameter \
  --region "$REGION" \
  --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id \
  --query 'Parameter.Value' \
  --output text)

INSTANCE_ID=$(aws ec2 run-instances \
  --region "$REGION" \
  --image-id "$AMI_ID" \
  --instance-type t3.micro \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=ltc-practice},{Key=project,Value=ltc-phase4}]' \
  --query 'Instances[0].InstanceId' \
  --output text)

echo "$INSTANCE_ID"
```

Wait until AWS reports the instance as running, then inspect it:

```bash
aws ec2 wait instance-running --region "$REGION" --instance-ids "$INSTANCE_ID"

aws ec2 describe-instances \
  --region "$REGION" \
  --instance-ids "$INSTANCE_ID" \
  --query 'Reservations[0].Instances[0].{Id:InstanceId,Type:InstanceType,State:State.Name,PublicIp:PublicIpAddress,PrivateIp:PrivateIpAddress}' \
  --output table
```

```output
-----------------------------------------------------------------------------
|                             DescribeInstances                             |
+----------------------+-------------+------------+-----------+-------------+
|          Id          |  PrivateIp  |  PublicIp  |   State   |    Type     |
+----------------------+-------------+------------+-----------+-------------+
|  i-0123456789abcdef0 |  172.31.4.8 | 198.51.100.5 | running |  t3.micro   |
+----------------------+-------------+------------+-----------+-------------+
```

Terminate the instance and confirm it reaches `terminated`:

```bash
aws ec2 terminate-instances --region "$REGION" --instance-ids "$INSTANCE_ID"
aws ec2 wait instance-terminated --region "$REGION" --instance-ids "$INSTANCE_ID"
```

Check the EC2 console under **Volumes** and **Elastic IPs** to confirm no
unattached disks or IPs remain.

Further reading:
[Launch an EC2 instance with AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/cli-services-ec2-instances.html).

## Google Cloud

Create a small `e2-micro` VM with a label, then inspect it:

```bash
ZONE=us-central1-a

gcloud compute instances create vm-ltc-practice \
  --zone="$ZONE" \
  --machine-type=e2-micro \
  --image-family=ubuntu-2404-lts-amd64 \
  --image-project=ubuntu-os-cloud \
  --labels=project=ltc-phase4

gcloud compute instances describe vm-ltc-practice \
  --zone="$ZONE" \
  --format="table(name,machineType.basename(),status,networkInterfaces[0].networkIP,networkInterfaces[0].accessConfigs[0].natIP)"
```

```output
NAME             MACHINE_TYPE  STATUS   NETWORK_IP  NAT_IP
vm-ltc-practice  e2-micro      RUNNING  10.128.0.2  203.0.113.20
```

Delete the VM (its boot disk auto-deletes by default) and confirm it is gone:

```bash
gcloud compute instances delete vm-ltc-practice --zone="$ZONE" --quiet
gcloud compute instances list
```

Further reading:
[Create a Compute Engine VM with gcloud](https://docs.cloud.google.com/compute/docs/instances/create-start-instance).

## Check your billing dashboard later

A few hours after this exercise, open your provider's billing dashboard and
filter by your tag or label. Confirm no orphaned disks or public IPs
remain, compare what actually showed up against the pricing calculator
estimate from the first lesson, and note one way to trim cost without
breaking the workload (such as a cheaper region or smaller disk).

Every CLI command you just ran worked because your signed-in account had
permission to create and delete compute resources. Next, look at IAM to
see how cloud providers control who can touch what.
