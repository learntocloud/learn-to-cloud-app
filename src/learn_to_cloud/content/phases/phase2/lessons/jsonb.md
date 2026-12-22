The Journal Starter stores each entry's text in a single `jsonb` column called
`data`. The ID and timestamps are normal columns. The three journal answers,
`work`, `struggle`, and `intention`, are keys inside one JSON document. This
lesson shows how PostgreSQL stores JSON, how to read one key, and how to
change one key without touching the others.

Run the SQL in `practice.sql` in your `notes-db` dev container, with the
PostgreSQL extension from the last lesson. The `notes` table from `setup.sql`
has the same shape as the starter's `entries` table:

```sql
CREATE TABLE IF NOT EXISTS notes (
    id varchar PRIMARY KEY,
    data jsonb NOT NULL,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL
);
```

## json and jsonb

PostgreSQL has two JSON types. `json` keeps your text exactly as you typed it.
`jsonb` parses it once and stores a binary form. That makes `jsonb` faster to
search, and it can use indexes. Compare them:

```sql
SELECT '{"b": 1, "a": 2, "a": 3}'::json AS as_json, '{"b": 1, "a": 2, "a": 3}'::jsonb AS as_jsonb;
```

```output
         as_json          |     as_jsonb
--------------------------+------------------
 {"b": 1, "a": 2, "a": 3} | {"a": 3, "b": 1}
(1 row)
```

`::jsonb` casts a text literal to `jsonb`. The `jsonb` value has no duplicate
key, and the last `a` wins. Key order can change. Key order in a JSON object
does not matter, so do not depend on it.

PostgreSQL checks that the text is valid JSON:

```sql
SELECT '{"title": "Broken"'::jsonb;
```

```output
ERROR:  invalid input syntax for type json
DETAIL:  The input string ended unexpectedly.
```

## Insert JSON

A JSON document goes inside a single-quoted SQL string:

```sql
INSERT INTO notes (id, data, created_at, updated_at) VALUES
    ('n1', '{"title": "Compose", "body": "Healthchecks gate startup", "tag": "docker"}', now(), now()),
    ('n2', '{"title": "JSONB", "body": "Keys live in one column", "tag": "sql"}', now(), now());
```

`now()` returns the current time. The starter sets its timestamps in Python
instead and passes them to the query.

## Read one key

`->` returns a key as JSON. `->>` returns it as text:

```sql
SELECT data->'title' AS arrow, data->>'title' AS double_arrow FROM notes WHERE id = 'n1';
```

```output
   arrow   | double_arrow
-----------+--------------
 "Compose" | Compose
(1 row)
```

The JSON string keeps its quotes. Use `->>` when you compare with text in a
`WHERE`:

```sql
SELECT id, data->>'title' AS title FROM notes WHERE data->>'tag' = 'sql';
```

```output
 id | title
----+-------
 n2 | JSONB
(1 row)
```

`@>` asks "does the left document contain the right one?":
`WHERE data @> '{"tag": "docker"}'` returns `n1`.

A B-tree index cannot look inside a JSON document. A GIN index can. It records
every key and value in each document, so `@>` on a large table does not read
every row:

```sql
CREATE INDEX idx_notes_data_gin ON notes USING GIN (data);
```

`USING GIN` picks the index type. In psql, `\d notes` now lists
`"idx_notes_data_gin" gin (data)` under **Indexes**.

A missing key is not an error. It is `NULL`:

```sql
SELECT id, data->>'tag' AS tag FROM notes ORDER BY id;
```

```output
   id    |  tag
---------+--------
 n1      | docker
 n2      | sql
 welcome |
(3 rows)
```

The `welcome` note has no `tag`. The database does not enforce which keys a
document has. Your application must.

## Change one key with ||

`||` merges two `jsonb` objects. Keys on the right replace keys on the left.
Keys that only one side has are kept. `RETURNING` shows the stored result:

```sql
UPDATE notes
SET data = data || '{"body": "Healthchecks gate depends_on", "pinned": "yes"}'::jsonb,
    updated_at = now()
WHERE id = 'n1'
RETURNING data;
```

```output
                                              data
------------------------------------------------------------------------------------------------
 {"tag": "docker", "body": "Healthchecks gate depends_on", "title": "Compose", "pinned": "yes"}
(1 row)

UPDATE 1
```

`body` changed, `pinned` was added, and `title` and `tag` stayed. This is a
partial update. You send only the keys that change. The merge happens inside
one `UPDATE`, so two requests that change different keys at the same time do
not overwrite each other.

When the `WHERE` matches nothing, `RETURNING` gives back no rows:

```sql
UPDATE notes SET data = data || '{"title": "Gone"}'::jsonb WHERE id = 'missing' RETURNING id;
```

```output
 id
----
(0 rows)

UPDATE 0
```

Application code reads "no row" as "not found".

## Why a jsonb column

| Choice | Gains | Costs |
| --- | --- | --- |
| One column per field | The database enforces types and `NOT NULL` per field. | A new field needs `ALTER TABLE`. |
| One `jsonb` column | A new text field needs no schema change. `||` updates any subset of keys. | The database does not check which keys exist. |

The starter picks `jsonb` for the three text answers. Pydantic models check
the keys before a row is written. Values that every row needs and that the
database sorts by, such as `created_at`, stay as real columns.

> [!WARNING]
> If you insert a row by hand, include every key the API expects. The
> starter's repository reads `data["work"]`, `data["struggle"]`, and
> `data["intention"]` from every row. One row without a key makes listing
> entries fail.

## Find this in the starter

- `database_setup.sql` declares `data JSONB NOT NULL` and creates a GIN index
  named `idx_entries_data_gin`.
- `api/repositories/postgres_repository.py` has
  `SET data = data || $2::jsonb, updated_at = $3` with `RETURNING *` in
  `update_entry`.
- The same file's `create_entry` inserts the row with `RETURNING *`, so one
  round trip saves the entry and returns it.
- The comment above the `update_entry` query explains why the merge happens
  inside PostgreSQL.

Notice what you just practiced in SQL: `->>` extracts text for `WHERE`,
`||` merges partial updates inside one statement, a GIN index speeds up
`@>`, and `UPDATE 0` with an empty `RETURNING` tells application code
the row was not found. Next, drive these exact queries from async Python
using `asyncpg`.

Want more detail? The PostgreSQL docs on
[JSON functions and operators](https://www.postgresql.org/docs/15/functions-json.html)
list every operator used here.
