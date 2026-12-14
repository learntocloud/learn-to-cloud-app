The private subnet keeps PostgreSQL off the internet. PostgreSQL's own
controls decide who can log in once traffic arrives: a least-privilege role,
host-based authentication, and required TLS.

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

## Require TLS on managed PostgreSQL

Managed services manage `pg_hba.conf` for you. You enforce TLS with a server
setting instead:

- **Azure:** `require_secure_transport` server parameter
- **AWS:** `rds.force_ssl` parameter
- **Google Cloud:** the instance's SSL mode (`--require-ssl` in the deploy lesson)

Check that enforcement is on. Then add `?sslmode=require` to your
`DATABASE_URL` (or pass SSL in `asyncpg`).

## Further reading

- [PostgreSQL `pg_hba.conf` documentation](https://www.postgresql.org/docs/current/auth-pg-hba-conf.html)
- [PostgreSQL roles and privileges](https://www.postgresql.org/docs/current/user-manag.html)

Carry these controls into the next lesson: the dedicated `journal_app` role
instead of the `postgres` superuser, top-down `pg_hba.conf` rules, and TLS
required on every connection (`hostssl` and `sslmode=require`). Next,
provision and validate your private PostgreSQL tier.
