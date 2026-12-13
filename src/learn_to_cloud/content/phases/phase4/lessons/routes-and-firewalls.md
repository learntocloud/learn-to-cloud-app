A subnet by itself is just a range of IP addresses. What turns one subnet into
a public tier and another into a private tier is two things: **routes** (where
packets go) and **firewall rules** (which packets are allowed).

## Routes: public vs. private subnets

Every virtual network starts with a local route so subnets inside the same
network can talk to each other. Internet access is decided by the default route
(`0.0.0.0/0`):

- **Public / app subnet:** routes `0.0.0.0/0` to an internet gateway (and the
  resource or load balancer has a public IP).
- **Private / database subnet:** has no public IP and no direct route to the
  internet. If a private VM needs outbound internet access for OS patches or
  package installs, it routes `0.0.0.0/0` through a **NAT gateway** (Azure NAT
  Gateway, AWS NAT Gateway, or Google Cloud NAT).

> [!TIP]
> A managed database (RDS, Azure Database for PostgreSQL, Cloud SQL) does not
> even need a NAT gateway for OS updates. The provider patches it through its
> own control plane. Skipping an unneeded NAT gateway can save you $30+ a month
> during Phase 4.

## Stateful firewalls and least-privilege rules

Cloud firewalls (Azure NSGs, AWS Security Groups, Google Cloud VPC firewall
rules) are **stateful**: allow an inbound request on port `443`, and the reply
packets are allowed back automatically.

For the Journal API, your firewall policy should be small enough to read in ten
seconds:

| Tier | Inbound allow | Inbound deny / omit | Outbound |
| --- | --- | --- | --- |
| App tier | `443/tcp` (and `80/tcp` only if redirecting to HTTPS or solving Let's Encrypt) from `0.0.0.0/0` | **No `22/tcp` (SSH) or `3389/tcp` (RDP) from `0.0.0.0/0`** | HTTPS (`443`) to AI API and package repos; `5432/tcp` to DB tier |
| DB tier | `5432/tcp` from the **app tier only** (by security group, NSG/subnet CIDR, or tag) | Everything else, especially `0.0.0.0/0` | None required for managed DB |

## Why we close port 22 to the internet

The moment you attach a public IP to a Linux VM with port `22` open to
`0.0.0.0/0`, bots start hammering it within minutes. Even with key-based SSH,
an exposed management port is unnecessary attack surface.

Instead of opening port 22 to the world, you will use **identity-aware access**
in a later lesson:

- **Azure:** Azure Bastion (or Just-In-Time access)
- **AWS:** Systems Manager Session Manager (zero inbound ports needed)
- **Google Cloud:** Identity-Aware Proxy (IAP) TCP forwarding (allow SSH only
  from Google's IAP range `35.235.240.0/20`)

## Provider-native network diagnostics

When traffic fails in the cloud, do not guess. Every provider gives you a path
analyzer that evaluates routes and firewall rules for you:

| Provider | Diagnostic tool | What it answers |
| --- | --- | --- |
| Azure | [Network Watcher IP flow verify](https://learn.microsoft.com/azure/network-watcher/ip-flow-verify-overview) | Which NSG rule allowed or denied a specific flow |
| AWS | [VPC Reachability Analyzer](https://docs.aws.amazon.com/vpc/latest/reachability/what-is-reachability-analyzer.html) | Full hop-by-hop path across route tables, gateways, NACLs, and security groups |
| Google Cloud | [Connectivity Tests](https://docs.cloud.google.com/network-intelligence-center/docs/connectivity-tests/concepts/overview) | Simulated packet trace across VPC routes and firewall rules |

## Further reading

- [Azure Network Security Groups overview](https://learn.microsoft.com/azure/virtual-network/network-security-groups-overview)
- [Amazon VPC security groups and route tables](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html)
- [Google Cloud VPC firewall rules](https://docs.cloud.google.com/firewall/docs/firewalls)

## Check your understanding

What makes a subnet private? Why can you skip a NAT gateway if you only run a
managed database in the private tier? Why do we keep port 22 closed to
`0.0.0.0/0`?

You are done when you can list the exact inbound firewall rules for both the
app tier and the database tier, and name your provider's network path
diagnostic tool.
