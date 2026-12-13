Everything in this phase so far, subnets, routes, NAT, firewalls, also exists
in the cloud. The providers just give each piece a product name. This lesson
maps the concepts to those names and walks through the design you will see
most often. Then the networking lab will hand you a broken copy of it.

## The same ideas, different names

A cloud private network is a block of private addresses that only your
resources live in. You cut it into subnets, attach route tables, and add
gateways and firewall rules. No cables, but the logic is the same as on a
physical network.

| Concept | AWS | Azure | Google Cloud |
| --- | --- | --- | --- |
| Private network | VPC (one region) | Virtual network, VNet (one region) | VPC network (global) |
| Subnet | Subnet (one Availability Zone) | Subnet | Subnet (one region) |
| Route table | Route table, per subnet | System routes, plus route tables with user-defined routes (UDRs) | Routes, defined for the whole network |
| Internet gateway | Internet gateway | No separate resource. A public IP, or default outbound access on older setups | Default route to the default internet gateway |
| NAT | NAT gateway | NAT Gateway | Cloud NAT |
| Firewall | Security groups (per interface), network ACLs (per subnet) | Network security groups (NSGs), per subnet or interface | VPC firewall rules |

The differences that bite people:

- **Scope.** A Google Cloud VPC network spans every region. Only its subnets
  are regional. AWS VPCs and Azure VNets live in one region.
- **The way out.** In a VPC you create, AWS makes you add an internet gateway
  and a route to it. The default VPC comes with both. Azure and Google Cloud
  give you the route already. What decides if a VM can reach the internet is
  usually a public IP or NAT. Azure has also
  moved new VNets to private subnets by default. A VM there needs a public
  IP or a NAT Gateway to get out.
- **Stateful or not.** Security groups, NSGs, and Google Cloud firewall rules
  are stateful. Allow a request in, and the reply is allowed back out. AWS
  network ACLs are stateless. You need a rule for each direction.

## A public and private subnet design

This is the pattern behind most cloud apps. The web tier faces the internet.
The database never does.

```text
VPC / VNet 10.0.0.0/16
|
+-- Public subnet 10.0.1.0/24
|     web VM (public IP)
|     NAT gateway
|     route: 0.0.0.0/0 -> internet gateway
|     firewall: allow 443 from 0.0.0.0/0
|
+-- Private subnet 10.0.2.0/24
      database VM (no public IP)
      route: 0.0.0.0/0 -> NAT gateway
      firewall: allow 5432 from 10.0.1.0/24 only
```

Each `/24` holds 256 addresses. Providers reserve a few in each subnet, so
you get slightly fewer to use. AWS and Azure reserve five. Google Cloud
reserves four.

Walk through the traffic:

- A user hits the web VM on `443`. The public subnet routes to the internet,
  the VM has a public IP, and the firewall allows `443`.
- The web VM talks to the database on `5432`. Both subnets are inside
  `10.0.0.0/16`, so the local route handles it. The firewall allows only the
  web subnet.
- The database downloads a security patch. Its default route sends traffic
  to NAT. NAT swaps in a public address on the way out. Nothing on the
  internet can start a connection back in.

> [!NOTE]
> Where the NAT sits differs by provider. In AWS, a zonal NAT gateway lives
> in a public subnet. The newer regional NAT gateway works at the VPC level
> and needs no public subnet. In Azure, you attach a NAT Gateway to the
> private subnet. Cloud NAT in Google Cloud is configured on a Cloud Router,
> not placed in a subnet.

## How it breaks

Every piece in that diagram is one setting away from an outage. A missing
default route. A NAT that is not attached. A firewall rule on the wrong port
or from the wrong source range. A subnet that overlaps another one.

That is exactly what the networking lab does. You get a version of this
design with problems planted in it. Your job is to find them with the tools
from this phase. Check DNS, then routes, then ports, then the app. Then read
the route tables and firewall rules in your provider's console or CLI to
confirm what you suspect. In my experience, the fix is usually one line. The
work is finding which line.

You are done when you can name the resource for each row of the table in your
provider, sketch the public and private subnet design from memory, and
explain how the private database reaches the internet without being
reachable from it.

Prefer video? Pick your provider: [AWS](https://www.youtube.com/watch?v=2doSoMN2xvI) · [Azure](https://www.youtube.com/watch?v=9DuTWSvsLXM) · [Google Cloud](https://www.youtube.com/watch?v=XLaFU1t9pM8).
