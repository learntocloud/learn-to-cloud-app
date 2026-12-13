Your Journal API needs PostgreSQL. In the cloud, you have two main ways to run
it: pay the provider to run a **managed PostgreSQL service**, or install
PostgreSQL yourself on a **Linux VM** in your private subnet. Both work for the
Phase 4 capstone, so pick the one that fits your budget and what you want to
practice.

## Managed vs. self-hosted at a glance

| Factor | Managed PostgreSQL | Self-hosted PostgreSQL on a VM |
| --- | --- | --- |
| Backups & point-in-time recovery | Automated out of the box | You configure `pg_dump` / WAL archiving and test restores |
| OS & Postgres patching | Handled by the provider | You patch Ubuntu and PostgreSQL |
| TLS certificates | Managed automatically | You generate and renew certificates |
| Private networking | Delegated subnet / private subnet / Cloud SQL Private IP | Lives directly in your private DB subnet |
| Cost (smallest tier) | ~$12–$20/month (free tiers available on new accounts) | ~$5–$10/month for a tiny VM + disk |

## What each cloud offers

| Provider | Managed PostgreSQL service | Smallest learning tier | Official docs |
| --- | --- | --- | --- |
| Azure | Azure Database for PostgreSQL – Flexible Server | Burstable `Standard_B1ms` | [Azure PostgreSQL options](https://learn.microsoft.com/azure/postgresql/configure-maintain/overview-postgres-choose-server-options) |
| AWS | Amazon RDS for PostgreSQL | `db.t4g.micro` or `db.t3.micro` | [Amazon RDS for PostgreSQL](https://aws.amazon.com/rds/postgresql/) |
| Google Cloud | Cloud SQL for PostgreSQL | `db-f1-micro` (Enterprise edition) | [Cloud SQL for PostgreSQL](https://docs.cloud.google.com/sql/docs/postgres/introduction) |

> [!TIP]
> On real cloud teams, managed PostgreSQL is the default choice. Running a
> database yourself means owning backups, failover, disk expansion, and
> security patches. Self-hosting on a private VM is still a great learning
> exercise if you want to see `pg_hba.conf` and `postgresql.conf` up close,
> just remember you own every piece of it.

## How to choose for Phase 4

- Choose **managed PostgreSQL** if you want the production pattern most cloud
  engineers use and have free-tier credits or ~$15/month of budget for the
  duration of Phase 4.
- Choose **PostgreSQL on a private VM** if you want lower cost or want hands-on
  practice configuring PostgreSQL itself.

Whichever you pick, the capstone requirement is identical: PostgreSQL sits on a
private tier, accepts connections from the API tier over a private IP, and is
unreachable from the public internet.

## Check your understanding

What operational work does a managed PostgreSQL service take off your plate?
When might a team still choose self-hosted PostgreSQL on a VM?

You are done when you have chosen either managed PostgreSQL or VM-hosted
PostgreSQL for your Phase 4 deployment and priced its monthly cost in your
provider's calculator.
