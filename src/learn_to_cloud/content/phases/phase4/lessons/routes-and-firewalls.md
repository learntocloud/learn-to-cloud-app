Routes decide where packets go. Firewall rules decide which packets are
allowed. Phase 2 covered both, plus NAT and stateful security groups. Here we
write the exact routes and rules for the Journal API.

## Routes for each tier

- **App subnet:** routes `0.0.0.0/0` to the internet. The VM or load balancer
  has a public IP.
- **DB subnet:** no public IP and no direct internet route. A self-hosted
  database VM that needs OS patches sends `0.0.0.0/0` through a **NAT
  gateway** (Azure NAT Gateway, AWS NAT Gateway, or Google Cloud NAT).

> [!TIP]
> A managed database (RDS, Azure Database for PostgreSQL, Cloud SQL) does not
> need a NAT gateway. The provider patches it through its own control plane.
> Skipping an unneeded NAT gateway can save you $30+ a month during Phase 4.

## The Journal API firewall policy

Your firewall policy should be small enough to read in ten seconds. Cloud
firewalls are stateful, so you only write inbound allow rules for new
connections.

| Tier | Inbound allow | Inbound deny / omit | Outbound |
| --- | --- | --- | --- |
| App tier | `443/tcp` (and `80/tcp` only if redirecting to HTTPS or solving Let's Encrypt) from `0.0.0.0/0` | **No `22/tcp` (SSH) or `3389/tcp` (RDP) from `0.0.0.0/0`** | HTTPS (`443`) to AI API and package repos; `5432/tcp` to DB tier |
| DB tier | `5432/tcp` from the **app tier only** (by security group, NSG/subnet CIDR, or tag) | Everything else, especially `0.0.0.0/0` | None required for managed DB |

## No public SSH: use identity-aware access

An open port `22` on a public IP draws bot traffic within minutes. Key-based
SSH does not remove that attack surface. So the capstone keeps port `22`
closed to the internet. You open a shell through an identity-aware service
instead. Your cloud identity authorizes each session, and the provider logs
it.

| Provider | Access service | Inbound rule needed |
| --- | --- | --- |
| Azure | Azure Bastion (or Just-In-Time access) | None from the internet |
| AWS | Systems Manager Session Manager | None |
| Google Cloud | Identity-Aware Proxy (IAP) TCP forwarding | `22/tcp` from Google's IAP range `35.235.240.0/20` only |

You will use your provider's service in a later practice lesson.

## Provider-native network diagnostics

When traffic fails, do not guess. Each provider has a path analyzer that
evaluates routes and firewall rules for you:

| Provider | Diagnostic tool | What it answers |
| --- | --- | --- |
| Azure | [Network Watcher IP flow verify](https://learn.microsoft.com/azure/network-watcher/ip-flow-verify-overview) | Which NSG rule allowed or denied a specific flow |
| AWS | [VPC Reachability Analyzer](https://docs.aws.amazon.com/vpc/latest/reachability/what-is-reachability-analyzer.html) | Full hop-by-hop path across route tables, gateways, NACLs, and security groups |
| Google Cloud | [Connectivity Tests](https://docs.cloud.google.com/network-intelligence-center/docs/connectivity-tests/concepts/overview) | Simulated packet trace across VPC routes and firewall rules |

## Further reading

- [Azure Network Security Groups overview](https://learn.microsoft.com/azure/virtual-network/network-security-groups-overview)
- [Amazon VPC security groups and route tables](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html)
- [Google Cloud VPC firewall rules](https://docs.cloud.google.com/firewall/docs/firewalls)

Keep the inbound rule list and your provider's diagnostic tool handy:
inbound `443` on the app tier, no public `22`, and `5432` on the database tier
from the app tier only. Next, see how managed PostgreSQL attaches to that
private tier on each cloud.
