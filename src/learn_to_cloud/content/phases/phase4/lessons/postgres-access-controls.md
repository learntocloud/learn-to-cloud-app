A private subnet is your first wall, not your only wall. If someone compromises
another VM inside the same network, or if a firewall rule is ever misconfigured,
PostgreSQL's own access controls are what stop an easy takeover. That idea,
stacking independent protections, is **defense in depth**.

## The four layers protecting PostgreSQL

```text
1. Network layer     Private subnet / private endpoint + firewall (5432 from app tier only)
2. Transport layer   TLS encryption in transit (sslmode=require)
3. Host auth layer   pg_hba.conf (who can connect, from where, with what auth method)
4. Database layer    Dedicated least-privilege app role (not the postgres superuser)
```

## Never run your app as the superuser

In local development, `DATABASE_URL` often uses the default `postgres`
superuser. Do not do that in the cloud. A superuser can drop databases, read
server files, and change server settings.

Instead, create a dedicated application role (`journal_app`) that only has the
privileges the Journal API needs on the `career_journal` database:

```sql
CREATE DATABASE career_journal;

CREATE ROLE journal_app WITH LOGIN PASSWORD 'REPLACE_WITH_STRONG_PASSWORD';

\connect career_journal

GRANT CONNECT ON DATABASE career_journal TO journal_app;
GRANT USAGE ON SCHEMA public TO journal_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO journal_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO journal_app;
```

Notice what `journal_app` does **not** have: `SUPERUSER`, `CREATEDB`,
`CREATEROLE`, or `DROP TABLE` on tables it does not own. Keep the admin role
for schema migrations only.

## Host-based authentication (`pg_hba.conf`)

PostgreSQL checks `pg_hba.conf` top to bottom for every incoming connection and
uses the **first matching line**:

```text
# TYPE     DATABASE        USER         ADDRESS          METHOD
hostssl    career_journal  journal_app  10.10.1.0/24     scram-sha-256
host       all             all          0.0.0.0/0        reject
```

Three things to notice in those two lines:

- **`hostssl`** rejects any connection that does not use TLS. Plain `host`
  allows unencrypted passwords over the wire.
- **`10.10.1.0/24`** restricts logins to your app subnet, backing up your cloud
  firewall rule.
- **`scram-sha-256`** is PostgreSQL's modern password authentication method.
  Never use `trust` (no password) or legacy `md5` on a network-reachable server.

> [!NOTE]
> Managed PostgreSQL services manage `pg_hba.conf` for you, and enforce TLS
> (`require_secure_transport` / `rds.force_ssl`) through server parameters.
> Check that TLS enforcement is turned on and include `?sslmode=require` in
> your `DATABASE_URL` (or pass SSL in `asyncpg`).

## Further reading

- [PostgreSQL `pg_hba.conf` documentation](https://www.postgresql.org/docs/current/auth-pg-hba-conf.html)
- [Azure Private Endpoint overview](https://learn.microsoft.com/azure/private-link/private-endpoint-overview)
- [Amazon RDS VPC access control](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html)
- [Cloud SQL Private IP](https://docs.cloud.google.com/sql/docs/postgres/private-ip)

## Check your understanding

Why should the Journal API connect as `journal_app` instead of `postgres`? What
is the difference between `host` and `hostssl` in `pg_hba.conf`? Why does order
matter in `pg_hba.conf`?

You are done when you can describe all four layers of PostgreSQL access control
and write the least-privilege grants for `journal_app`.
