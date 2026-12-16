---
name: prod-db
description: Query production PostgreSQL with Entra ID authentication, or reset a user's production verification attempts after preview and explicit confirmation. Use for production database lookups, ad-hoc queries, "reset prod submissions", "undo prod verification", or "reset prod for <username>".
---

# Production Database

Default to read-only queries. Require Azure CLI authentication and `psql`.
Discover the current PostgreSQL host from Terraform output or Azure; never
hard-code its generated suffix.

## Connect

Authenticate with an OSS RDBMS access token and the signed-in Entra principal:

```bash
export PGPASSWORD="$(az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv)"
export PG_USER="$(az ad signed-in-user show --query displayName -o tsv)"
psql -h "$PG_HOST" -d learntocloud -U "$PG_USER" --set=sslmode=require -P pager=off
```

Read `src/learn_to_cloud/models.py` for the current tables and keys before you
query.

Use bounded results and parameter-safe SQL. Never print tokens. For writes,
show the exact affected rows, explain rollback behavior, and obtain explicit
confirmation before executing a transaction.

If temporary firewall access is necessary, obtain confirmation before adding a
narrow rule for the current IP, record its name, and remove it after the query.

## Learner funnel

Use this for internal questions about sign-ups, progress, drop-off, or
graduates. The results are for maintainers only. Do not publish ratios that
use sign-ups as the denominator.

```bash
uv run python scripts/learner_funnel.py | psql -h "$PG_HOST" -d learntocloud \
  -U "$PG_USER" --set=sslmode=require -v ON_ERROR_STOP=1 -P pager=off
```

The script builds read-only SQL from the packaged curriculum, so phase and
requirement mappings stay current. It prints two tables:

- **Learner funnel**: learners per stage, for all users and per sign-up year.
  `pct_of_passed_one` uses learners who passed one or more verifications as
  the denominator. Phases do not have to be done in order, so
  `pct_of_previous` can be more than 100.
- **Requirement drop-off**: for each requirement, the learners who tried it,
  passed it, and have not passed it yet. The requirement with the highest
  `not_yet_passed` count is where most learners stop.

## Reset verification attempts

This is a destructive production operation.

1. Resolve the GitHub username through `users`; do not use remembered IDs.
2. Resolve any requested requirement slug to its UUID from the current
   curriculum artifact.
3. Preview matching rows from `verification_attempts`, including `id`,
   `requirement_uuid`, `outcome`, and timestamps. Scope by `user_id` and,
   unless resetting everything was explicit, `requirement_uuid`.
4. Show the exact count and scope, then obtain explicit user confirmation.
5. Delete only the previewed scope in one transaction using the same predicates.
   Use `RETURNING id` and verify the remaining count before commit.
6. Re-query after commit and report the deleted and remaining counts.

Progress is derived from `verification_attempts`; no counter requires updating.
Do not broaden a requirement-scoped reset to all attempts. If the schema,
username, or slug cannot be resolved unambiguously, stop without deleting.
