The capstone's database rule is simple: PostgreSQL accepts connections from
your API over a private IP, and never from the public internet. A self-hosted
PostgreSQL VM in your DB subnet already meets that rule. Each managed service
attaches to your network in its own way.

## How each provider keeps managed PostgreSQL private

| Provider | Private connectivity pattern | How DNS and routing work | Official docs |
| --- | --- | --- | --- |
| Azure | **VNet Integration (delegated subnet)** or **Private Endpoint** | Delegated subnet injects PostgreSQL Flexible Server directly into your DB subnet; Private Endpoint places a private NIC in your VNet. Both rely on an Azure Private DNS zone linked to the VNet | [Azure Private Endpoint overview](https://learn.microsoft.com/azure/private-link/private-endpoint-overview) |
| AWS | **RDS in private subnets** (`PubliclyAccessible = false`) | RDS gets a private IP inside your VPC's DB subnet group; RDS security group allows `5432` only from the app security group | [Amazon RDS in a VPC](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html) |
| Google Cloud | **Cloud SQL Private IP** (Private Services Access) | You allocate an internal IP range and peer your VPC with Google's service producer network; Cloud SQL gets an IP from that private range | [Cloud SQL Private IP](https://docs.cloud.google.com/sql/docs/postgres/private-ip) |

## Troubleshoot private DNS first

Most broken private database setups are DNS problems. Your app connects to a
hostname, so that name must resolve to a private address. Before you debug
`asyncpg` or `DATABASE_URL`, run this from the app VM:

```bash
dig +short "<DB_HOST>"   # or: nslookup "<DB_HOST>"
```

A private address (`10.x.x.x`) is correct. A public IP or `NXDOMAIN` means the
VM cannot see the private record. Check where your provider keeps it:

- **Azure:** The private DNS zone must have a virtual network link to your
  VNet. Run `az network private-dns link vnet list --resource-group rg-ltc-net --zone-name <ZONE>`.
- **AWS:** RDS publishes the record. A private instance resolves to its
  private IP. If lookups fail inside the VPC, check that `enableDnsSupport` is
  `true` with `aws ec2 describe-vpc-attribute --vpc-id "$VPC_ID" --attribute enableDnsSupport`.
- **Google Cloud:** Connect to the Cloud SQL private IP directly. If you add a
  DNS name, its Cloud DNS private zone must list your VPC. Run
  `gcloud dns managed-zones describe <ZONE>`.

Keep your provider's private database pattern and this DNS check in mind when
you provision PostgreSQL later. First, build the segmented two-tier network
itself from the CLI in the next lesson.
