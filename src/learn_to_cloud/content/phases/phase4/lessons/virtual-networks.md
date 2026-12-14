Phase 2 covered CIDR blocks, subnets, and how VPCs and VNets map across
providers (see Phase 2's subnetting and cloud VPC lessons). Now we apply that
to the actual network for your Journal API. Plan the addresses first. Changing
a CIDR block after resources exist is painful.

## The two-tier layout for the Journal API

Your Journal API only needs two network tiers:

```text
Virtual network: 10.10.0.0/16
|
+-- App subnet:  10.10.1.0/24
|     Journal API VM or app tier
|     Reachable on HTTPS (443)
|
+-- DB subnet:   10.10.2.0/24
      PostgreSQL (private only)
      Reachable on 5432 from 10.10.1.0/24 only
```

Two choices keep this plan safe to extend:

1. **Avoid default ranges.** `10.10.0.0/16` does not collide with common
   defaults like `10.0.0.0/16` or `172.31.0.0/16`. That matters if you peer
   this network or connect a VPN later.
2. **Leave room to grow.** Using only `.1.0/24` and `.2.0/24` keeps `.3.0/24`
   and beyond free for a second Availability Zone, a bastion subnet, or a
   private endpoint subnet.

## Provider differences for the database tier

| Detail | Azure (VNet) | AWS (VPC) | Google Cloud (VPC) |
| --- | --- | --- | --- |
| Subnet scope | Spans all zones in the region | One Availability Zone | One region (spans all zones) |
| Database subnet need | One delegated or private-endpoint subnet is enough | RDS requires a DB subnet group across **at least two AZs** (add `10.10.3.0/24` in a second AZ) | Cloud SQL Private IP uses a separate peered range that you reserve later |

> [!NOTE]
> If you plan to use Amazon RDS on AWS, add a second private database subnet
> (`10.10.3.0/24`) in a second Availability Zone now. RDS will not create a DB
> subnet group with only one AZ.

## Do not use the default network for the capstone

Default VPCs and auto-created networks are built for quick demos. They often
put every subnet on a public route and include broad firewall rules. Build
your own segmented network so you know every route and rule in the path.

## Further reading

- [Azure VNet planning and design](https://learn.microsoft.com/azure/virtual-network/virtual-network-vnet-plan-design-arm)
- [Amazon VPC and CIDR blocks](https://docs.aws.amazon.com/vpc/latest/userguide/what-is-amazon-vpc.html)
- [Google Cloud VPC networks and subnets](https://docs.cloud.google.com/vpc/docs/vpc)

Write down your network CIDR, app subnet CIDR, and private database subnet
CIDR(s) for your provider and region before you build anything. Include a
second AZ subnet if you plan to use Amazon RDS. Next, add the routes and
firewall rules that turn one subnet into a public tier and the other into a
private tier.
