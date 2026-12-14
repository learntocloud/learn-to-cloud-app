Your Journal API needs PostgreSQL. You can pay the provider for a **managed
PostgreSQL service**, or install PostgreSQL yourself on a **Linux VM** in your
private DB subnet. Both meet the Phase 4 capstone rule, so pick based on budget
and what you want to practice.

## Managed vs. self-hosted at a glance

| Factor | Managed PostgreSQL | Self-hosted PostgreSQL on a VM |
| --- | --- | --- |
| Backups & point-in-time recovery | Automated out of the box | You configure `pg_dump` / WAL archiving and test restores |
| OS & Postgres patching | Handled by the provider | You patch Ubuntu and PostgreSQL |
| TLS certificates | Managed automatically | You generate and renew certificates |
| Cost (smallest tier) | ~$12–$20/month (free tiers available on new accounts) | ~$5–$10/month for a tiny VM + disk |

## What each cloud offers

| Provider | Managed PostgreSQL service | Smallest learning tier | Official docs |
| --- | --- | --- | --- |
| Azure | Azure Database for PostgreSQL – Flexible Server | Burstable `Standard_B1ms` | [Azure PostgreSQL options](https://learn.microsoft.com/azure/postgresql/configure-maintain/overview-postgres-choose-server-options) |
| AWS | Amazon RDS for PostgreSQL | `db.t4g.micro` or `db.t3.micro` | [Amazon RDS for PostgreSQL](https://aws.amazon.com/rds/postgresql/) |
| Google Cloud | Cloud SQL for PostgreSQL | `db-f1-micro` (Enterprise edition) | [Cloud SQL for PostgreSQL](https://docs.cloud.google.com/sql/docs/postgres/introduction) |

## How to choose for Phase 4

- Choose **managed PostgreSQL** if you want the default pattern on real cloud
  teams and have free-tier credits or ~$15/month of budget for Phase 4.
- Choose **PostgreSQL on a private VM** if you want lower cost or want to see
  `pg_hba.conf` and `postgresql.conf` up close. You then own backups, failover,
  disk growth, and security patches.

Pick your option now (managed PostgreSQL or private-VM PostgreSQL) and
price its monthly cost in your provider's calculator before you
provision it. Next, control who can log in to that database, from where,
and over what connection.
