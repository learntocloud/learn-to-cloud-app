In Phase 3, the Journal API ran on your laptop for free. In the cloud, every
virtual machine, disk, and public IP address runs a meter. Picking the right VM
size is not about guessing the biggest box you can afford. It is about matching
the machine to the workload and knowing every line item before you click create.

## What makes up a VM

A cloud virtual machine is someone else's server sliced into smaller pieces.
When you pick a VM size, you choose four things at once:

- **vCPU:** virtual CPU cores. A small FastAPI app handles hundreds of requests
  on 1 or 2 vCPUs.
- **Memory (RAM):** Python, `uvicorn`, and the OS need roughly 512 MB to 1 GB
  to sit comfortably with room for dependencies and spikes.
- **Disk:** the OS disk is billed separately from the VM itself. It keeps
  costing money even while the VM is stopped.
- **Network:** inbound traffic from the internet is usually free. Outbound
  traffic (egress) and static public IP addresses cost money.

## VM families and what they mean

Providers group VMs into families based on the ratio of CPU to memory. For
learning and small web APIs, you almost always want a **general-purpose**
family, often a **burstable** tier. Burstable VMs give you a low baseline of
CPU and let you burst higher when traffic arrives.

| Provider | Good starter size for the Journal API | Specs | Official sizing guide |
| --- | --- | --- | --- |
| Azure | `Standard_B1s` or `Standard_B2s` | 1–2 vCPU, 1–4 GB RAM | [Azure VM sizes](https://learn.microsoft.com/azure/virtual-machines/sizes/overview) |
| AWS | `t3.micro` or `t3.small` | 2 vCPU, 1–2 GB RAM | [Amazon EC2 instance types](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instance-types.html) |
| Google Cloud | `e2-micro` or `e2-small` | 2 vCPU (shared), 1–2 GB RAM | [Compute Engine machine families](https://docs.cloud.google.com/compute/docs/machine-resource) |

> [!TIP]
> Start small. You can resize a VM up in two minutes if it runs out of memory.
> You cannot get back money spent on an oversized VM you forgot over the
> weekend.

## The four billing traps that catch beginners

Most surprise cloud bills do not come from the VM's hourly rate. They come from
the pieces attached to it:

1. **Stopped is not free.** Stopping a VM inside the OS (`sudo shutdown`) can
   still bill you for compute. Even when you deallocate or stop it through the
   cloud provider, the attached disk and reserved public IP keep billing.
2. **Orphaned disks and IPs.** Deleting a VM does not always delete its disk,
   public IP, or network interface unless you tell it to.
3. **NAT gateways and load balancers.** These bill by the hour even when zero
   requests pass through them.
4. **Region differences.** The exact same VM size can cost 10% to 30% more in
   one region than another.

## Estimate one month before you build

Before you create any compute in the next lessons, open your provider's pricing
calculator and price out one month of:

- 1 small Linux VM running 730 hours (one full month)
- 1 small OS disk (20–30 GB standard SSD)
- 1 public IP address
- 5 GB of outbound internet traffic

| Provider | Pricing calculator |
| --- | --- |
| Azure | [Azure Pricing Calculator](https://azure.microsoft.com/pricing/calculator/) |
| AWS | [AWS Pricing Calculator](https://calculator.aws/#/) |
| Google Cloud | [Google Cloud Pricing Calculator](https://cloud.google.com/products/calculator) |

Save the estimate (a screenshot or a short note in your repo). Notice which
line item drives most of the total. On a tiny VM, the disk and public IP often
cost almost as much as the VM itself.

## Check your understanding

Why does a stopped VM still show up on a bill? Which four items belong in a
basic VM monthly estimate? What makes a burstable general-purpose VM a good fit
for the Journal API?

You are done when you have picked a specific VM size for your provider, saved a
one-month cost estimate from the pricing calculator, and noted which line item
affects the total most.
