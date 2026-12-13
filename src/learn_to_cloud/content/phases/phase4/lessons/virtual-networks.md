In Phase 2 you saw how cloud VPCs and VNets map to subnets, routes, and
firewalls. Now you are going to design the actual network for your Journal API.
Getting the address plan right takes five minutes on paper and saves hours of
rebuilding later, because changing a CIDR block after resources exist is
painful.

## The two-tier layout for the Journal API

Your Journal API only needs two network tiers:

```text
Virtual network: 10.10.0.0/16  (65,536 addresses)
|
+-- App subnet:  10.10.1.0/24  (256 addresses)
|     Journal API VM or app tier
|     Reachable on HTTPS (443)
|
+-- DB subnet:   10.10.2.0/24  (256 addresses)
      PostgreSQL (private only)
      Reachable on 5432 from 10.10.1.0/24 only
```

Two rules keep this design clean:

1. **Non-overlapping CIDRs.** Subnets inside the same network cannot overlap,
   and your network should not overlap with any other network you might peer it
   with later (or with your home VPN). Picking `10.10.0.0/16` instead of the
   default `10.0.0.0/16` or `172.31.0.0/16` is a good habit.
2. **Leave room to grow.** A `/16` holds 256 `/24` subnets. Using `.1.0/24` and
   `.2.0/24` leaves `.3.0/24` and beyond free for a second Availability Zone,
   a bastion subnet, or a private endpoint subnet later.

## Provider differences you need to plan for

| Detail | Azure (VNet) | AWS (VPC) | Google Cloud (VPC) |
| --- | --- | --- | --- |
| Network scope | One region | One region | Global (subnets are regional) |
| Subnet scope | Spans all AZs in the region | One Availability Zone | One region (spans all zones) |
| Reserved IPs per subnet | 5 | 5 | 4 |
| Multi-AZ database note | One delegated or private-endpoint subnet is enough | RDS requires a DB subnet group across **at least two AZs** (add `10.10.3.0/24` in a second AZ) | Cloud SQL Private IP allocates a peered `/24` range automatically |

> [!NOTE]
> If you plan to use Amazon RDS on AWS, add a second private database subnet
> (`10.10.3.0/24`) in a second Availability Zone right now. RDS will refuse to
> create a DB subnet group with only one AZ.

## Do not use the default network for the capstone

Every cloud gives you a default VPC or lets you auto-create a VNet. Default
networks are built for quick demos, not isolation: they often put every subnet
on a public route and come with broad default firewall rules. Building your own
segmented network forces you to know every route and rule in the path.

## Further reading

- [Azure VNet planning and design](https://learn.microsoft.com/azure/virtual-network/virtual-network-vnet-plan-design-arm)
- [Amazon VPC and CIDR blocks](https://docs.aws.amazon.com/vpc/latest/userguide/what-is-amazon-vpc.html)
- [Google Cloud VPC networks and subnets](https://docs.cloud.google.com/vpc/docs/vpc)

## Check your understanding

Why should the app tier and database tier live in separate subnets? Why is
`10.10.0.0/16` split into `/24` subnets better than one giant `/16` subnet?
What extra subnet does Amazon RDS require?

You are done when you have written down your network CIDR, your app subnet
CIDR, and your private database subnet CIDR(s) for your chosen provider and
region.
