A relational database stores data in tables. A table has named columns, and
each row is one record. Every column has a type, and the database refuses data
that breaks your rules. SQL is the language you use to create tables and to
read or change rows. The Journal API keeps every entry in one PostgreSQL
table, so you need enough SQL to look inside it and fix it by hand.

I write SQL in VS Code, next to my code. Work in the `notes-db` dev container
from the last lesson.

## Connect the PostgreSQL extension

Microsoft publishes the **PostgreSQL** extension with the ID
`ms-ossdata.vscode-pgsql`. Your `devcontainer.json` lists it, so it is already
installed in the dev container. Other extensions share the name, so check the
ID and the publisher if you install it somewhere else.

> [!NOTE]
> Extensions install where VS Code runs your workspace. From the Extensions
> view, they install in the dev container or WSL window you have open. The
> `code --install-extension` command is different. Run from a normal Ubuntu
> terminal, it installs on the Windows side, and a WSL window does not use
> that copy.

1. Open the PostgreSQL view with `Ctrl+Alt+D` (`Cmd+Alt+D` on macOS).
2. Hover over **Connections**. Select **Add New Connection** (the plug icon
   with a small **+**).
3. On the **Parameters** tab, fill in the fields below. Select
   **Save & Connect**.

| Field | Value |
| --- | --- |
| **Server name** | `postgres` |
| **Authentication Type** | **Password** |
| **User name** | `postgres` |
| **Password** | `postgres` |
| **Save Password** | Your choice. Without it, VS Code asks each time. |
| **Database name** | `notes` |
| **Connection Name** | `notes-db` |

The connection shows a green indicator. The port is under **Advanced** and
defaults to `5432`. The extension runs in the dev container, so the server
name is `postgres`. From a local or WSL window, it would be `localhost`.
**Connection refused** means the database container is not running or the
name is wrong.

## Run a query

Create `practice.sql` in your project. Select the connection status at the top
of the editor and pick `notes-db`, or run **PGSQL: Connect (PostgreSQL)** from
the Command Palette.

`Ctrl+Shift+E` (`Cmd+Shift+E` on macOS) runs the file, or only the selected
text. `Ctrl+Shift+Enter` runs the statement under the cursor on every
platform. Rows appear on the **Results** tab. Statements that return no rows,
and errors, appear on the **Messages** tab. I show results below the way
`psql` prints them. The grid shows the same rows.

End each statement with `;`.

## Create a table

| Type | Holds |
| --- | --- |
| `text` | A string of any length. |
| `varchar(n)` | A string up to `n` characters. Plain `varchar` has no limit. |
| `integer` | A whole number. |
| `date` | A calendar date. |
| `timestamptz` | A point in time, with a time zone. |

```sql
CREATE TABLE tasks (
    id integer PRIMARY KEY,
    title text NOT NULL,
    status varchar(20) NOT NULL DEFAULT 'todo',
    due date,
    created_at timestamptz NOT NULL DEFAULT now()
);
```

`PRIMARY KEY` means each row has a unique, non-empty `id`. `NOT NULL` means
the column needs a value. `due` allows `NULL`, which means "no value".
`DEFAULT` fills a value when you leave the column out. Right-click the server
in the **Connections** tree and select **Refresh**. Expand the tree. The
levels are server, database, schema, and then folders such as **Tables**.
Find `tasks` and expand it to see its columns.

## Insert rows

```sql
INSERT INTO tasks (id, title, status, due) VALUES
    (1, 'Install Docker', 'done', '2026-01-05'),
    (2, 'Write the Compose file', 'doing', '2026-01-06'),
    (3, 'Learn JSONB', 'todo', '2026-01-09');
```

Strings and dates use single quotes. Now break the rules on purpose, one
statement at a time:

```sql
INSERT INTO tasks (id, title) VALUES (1, 'Duplicate id');
INSERT INTO tasks (id, status) VALUES (4, 'todo');
```

```text
ERROR:  duplicate key value violates unique constraint "tasks_pkey"
DETAIL:  Key (id)=(1) already exists.
ERROR:  null value in column "title" of relation "tasks" violates not-null constraint
DETAIL:  Failing row contains (4, null, todo, null, 2026-12-13 18:18:56.040606+00).
```

Each error names the rule and the bad value. `RETURNING` makes an `INSERT`,
`UPDATE`, or `DELETE` give back the rows it changed:

```sql
INSERT INTO tasks (id, title) VALUES (4, 'Read the asyncpg docs') RETURNING id, title, status, due;
```

```text
 id |         title         | status | due
----+-----------------------+--------+-----
  4 | Read the asyncpg docs | todo   |
(1 row)
```

## Read rows

`SELECT` picks columns. `WHERE` filters rows. `ORDER BY` sorts, ascending by
default.

```sql
SELECT id, title, status FROM tasks WHERE status <> 'done' ORDER BY due;
```

```text
 id |         title          | status
----+------------------------+--------
  2 | Write the Compose file | doing
  3 | Learn JSONB            | todo
  4 | Read the asyncpg docs  | todo
(3 rows)
```

`<>` means "not equal". Combine conditions with `AND` and `OR`. `LIMIT` caps
the number of rows.

## Indexes and \d

An index is a lookup structure that lets PostgreSQL find or sort rows without
reading the whole table. `PRIMARY KEY` creates one for you. Add one for a
column you often filter or sort by:

```sql
CREATE INDEX idx_tasks_due ON tasks (due);
```

Without `USING`, PostgreSQL builds a B-tree index. A B-tree keeps values in
order, so it helps `=`, `<`, `>`, and `ORDER BY`. Indexes matter on large
tables. On three rows, you will see no difference.

To see a table's columns and indexes, use `psql`. `\d` is a psql command, not
SQL, so the extension's query editor does not run it. From an Ubuntu terminal
outside VS Code:

```bash
docker exec -it notes-db-postgres psql -U postgres -d notes
```

At the `notes=#` prompt, type `\d tasks`:

```text
                                   Table "public.tasks"
   Column   |           Type           | Collation | Nullable |          Default
------------+--------------------------+-----------+----------+---------------------------
 id         | integer                  |           | not null |
 title      | text                     |           | not null |
 status     | character varying(20)    |           | not null | 'todo'::character varying
 due        | date                     |           |          |
 created_at | timestamp with time zone |           | not null | now()
Indexes:
    "tasks_pkey" PRIMARY KEY, btree (id)
    "idx_tasks_due" btree (due)
```

Type `\q` to quit psql.

## Update and delete rows

```sql
UPDATE tasks SET status = 'done' WHERE id = 2 RETURNING id, title, status;
DELETE FROM tasks WHERE id = 4 RETURNING id, title;
```

```text
 id |         title          | status
----+------------------------+--------
  2 | Write the Compose file | done
(1 row)

 id |         title
----+-----------------------
  4 | Read the asyncpg docs
(1 row)
```

If no row matches the `WHERE`, `RETURNING` gives back zero rows. Code can use
that to tell "updated" from "not found".

> [!WARNING]
> `UPDATE` and `DELETE` without `WHERE` change every row in the table. There
> is no undo. Before you run one, run a `SELECT` with the same `WHERE` and
> check the rows.

## Find this in the starter

- `database_setup.sql` has `CREATE TABLE IF NOT EXISTS entries` with a
  `VARCHAR PRIMARY KEY` and `NOT NULL` columns. It adds a B-tree index,
  `idx_entries_created_at`, and ends with `\d entries`, which works because
  psql runs the file.
- `api/repositories/postgres_repository.py` has
  `SELECT * FROM entries ORDER BY created_at DESC, id DESC` in
  `get_all_entries`.
- The same file has `DELETE FROM entries WHERE id = $1 RETURNING id` in
  `delete_entry`. It uses the returned row to report whether anything was
  deleted.
- `docs/reference/explore-database.md` connects an editor extension to the
  starter database with host `postgres` and database `career_journal`. It
  names a different extension that is also called PostgreSQL. The connection
  values are the same.

You are done when your `notes-db` connection shows a green indicator, `tasks`
appears in the **Connections** tree, you ran `INSERT`, `SELECT` with `WHERE`
and `ORDER BY`, `UPDATE`, and `DELETE` with `RETURNING`, `\d tasks` in psql
shows `idx_tasks_due`, and you can explain the two error messages above.

Prefer video? [PostgreSQL Tutorial for Beginners](https://www.youtube.com/watch?v=SpfIwlAYaKk) covers the same ideas.
