The Phase 4 capstone has one non-negotiable network rule: PostgreSQL must live
on a private tier that accepts connections from your API, and **not** from the
public internet.

If you host PostgreSQL yourself on a VM in your private subnet, private
connectivity is straightforward: it already sits on a private IP inside your
network. When you use a **managed** PostgreSQL service, each cloud connects it
to your private network a little differently.

## How each provider keeps managed PostgreSQL private

```text
App VM in your VNet / VPC (10.10.1.x)
   |
   |  TCP 5432 over private IP only (never leaves the provider backbone)
   v
Managed PostgreSQL (no public IP, no public firewall rule)
```

| Provider | Private connectivity pattern | How DNS and routing work | Official docs |
| --- | --- | --- | --- |
| Azure | **VNet Integration (delegated subnet)** or **Private Endpoint** | Delegated subnet injects PostgreSQL Flexible Server directly into your DB subnet; Private Endpoint places a private NIC in your VNet with a Private DNS Zone | [Azure Private Endpoint overview](https://learn.microsoft.com/azure/private-link/private-endpoint-overview) |
| AWS | **RDS in private subnets** (`PubliclyAccessible = false`) | RDS gets a private IP inside your VPC's DB subnet group; RDS security group allows `5432` only from the app security group | [Amazon RDS in a VPC](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html) |
| Google Cloud | **Cloud SQL Private IP** (Private Services Access) | You allocate an internal IP range and peer your VPC with Google's service producer network; Cloud SQL gets an IP from that private range | [Cloud SQL Private IP](https://docs.cloud.google.com/sql/docs/postgres/private-ip) |

## The mistake that breaks private database setups

The most common failure is forgetting **private DNS**. Your app connects to a
hostname like `my-db.postgres.database.azure.com` or
`my-db.xxxx.us-east-1.rds.amazonaws.com`.

- If DNS resolves to a **public IP**, your connection fails or leaves the
  private path.
- If DNS resolves to a **private IP** (`10.x.x.x`), traffic stays inside your
  network.

Before you debug `asyncpg` or `DATABASE_URL`, run `dig` or `nslookup` from the
app VM and check that the database hostname resolves to a private address.

> [!NOTE]
> Keeping the database private means your laptop cannot connect to it directly
> with `psql` or the VS Code PostgreSQL extension. That is the point. To run
> migrations or inspect tables, you connect to your app VM through your
> identity-aware access session and run `psql` from there.

## Check your understanding

What private connectivity pattern does your provider use for managed
PostgreSQL? Why can your laptop not connect directly to the database once it is
private, and how do you run schema migrations instead?

You are done when you can name the private database pattern for your chosen
provider and explain how to verify that the database hostname resolves to a
private IP.
