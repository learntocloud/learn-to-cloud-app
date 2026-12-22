Everything so far has happened on your own machine. A cloud VM is a Linux
computer you rent from your provider in minutes, and connecting to it over
SSH is the skill that turns it into a workspace. This lesson walks you
through one VM per provider: create it, allow SSH through the firewall, and
log in.

The [What is SSH](/phase/0/what-is-ssh) lesson explains the two questions
every SSH connection answers and which key file stays private. This lesson
assumes you have read it.

> [!WARNING]
> VMs cost money for as long as they run, even while idle. Create the
> smallest free-tier size your provider offers, and delete the VM (and its
> disk and IP address) when you are done practicing.

## Before you start

Two things must line up before SSH can connect:

- The VM's firewall must allow inbound **port 22** (SSH). Providers call it
  a security group, network security group, or firewall rule.
- You need the VM's **public IP address** and the **username** its image
  expects. Both are shown where you create the VM.

## Azure

Create a Ubuntu virtual machine in the
[Azure portal](https://portal.azure.com), choosing the smallest size the
free tier allows. Under networking, allow port 22 through the network
security group when the wizard offers it.

Then connect from your terminal:

```bash
ssh azureuser@VM-PUBLIC-IP
```

Follow
[Develop on a remote machine](https://learn.microsoft.com/training/modules/develop-on-remote-machine/)
for the full walkthrough, including connecting from VS Code.

## AWS

Launch an instance from the
[EC2 console](https://console.aws.amazon.com/), choosing a Ubuntu free-tier
image. Create or pick a key pair and download it when AWS prompts you. In
the security group, allow SSH (port 22) from your IP.

Then connect:

```bash
chmod 400 ~/path/to/my-key.pem
ssh -i ~/path/to/my-key.pem ubuntu@VM-PUBLIC-IP
```

Follow
[Connect to your Linux instance](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-linux-inst-ssh.html)
for details on each instance type and username.

## Google Cloud

Create a Z1 micro VM in the
[Compute Engine console](https://console.cloud.google.com/compute). The
easiest path is the browser SSH window in the VM list. From your own
terminal, install the `gcloud` CLI (the cloud CLI lesson covers it) and
run:

```bash
gcloud compute ssh your-vm-name --zone YOUR-ZONE
```

`gcloud` handles the key and username for you. Follow
[SSH into a Compute Engine VM](https://docs.cloud.google.com/compute/docs/connect/standard-ssh)
for firewall rules and identity-aware proxy setups.

## When you are done

Log out with `exit`, then delete the VM in your provider's console. Confirm
the attached disk and static IP are gone too, so nothing keeps billing.
Next, you will automate exactly this kind of setup with Terraform instead
of clicking through consoles.
