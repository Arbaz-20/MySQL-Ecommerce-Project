# Indexes on `users`

> Notebook: [`index.sql`](index.sql). Run it after the tables are loaded. It looks at the indexes `users` already has, checks how MySQL runs a prefix search with `EXPLAIN ANALYZE`, and adds two single-column indexes.

## What this notebook covers

| Concept | Syntax practiced |
|---------|------------------|
| Inspecting indexes | `SHOW INDEX FROM` |
| Query plans | `EXPLAIN ANALYZE` (MySQL 8.0.18+) |
| Counting | `COUNT(*)` with `IN (...)` |
| Creating indexes | `CREATE INDEX name ON table (column)` |

---

## Query-by-query walkthrough

Every statement below is one cell in [`index.sql`](index.sql). The `-- Q<n>` comment at the top of each cell matches the number here.

### Inspect the table

**Q1** `USE ecommerce;`

**Q2** `SHOW TABLES;` lists 9 tables in the saved run.

**Q3** `DESC users;`

**Q4** `SHOW INDEX FROM users;` returns 6 rows in the saved run: `PRIMARY` (id), `uq_users_email`, `uq_users_phone`, `idx_users_status`, `idx_users_role`, `idx_users_deleted_at`. All of them came from the `CREATE TABLE` in [UsersTable](../UsersTable/README.md).

### Query and EXPLAIN ANALYZE

**Q5** `WHERE email LIKE 'a%' ORDER BY id ASC` returns every email starting with "a" (saved run: 30 rows).

**Q6** `EXPLAIN ANALYZE` on Q5 **runs** the query and reports what actually happened. The saved plan:

```
-> Sort: users.id  (rows=30)
    -> Index range scan on users using uq_users_email over ('a' <= email <= 'a…')
```

The prefix `LIKE 'a%'` became a **range scan** on the unique email index, followed by a sort, because the index is in email order and the query asked for `id` order. A pattern with a leading wildcard (`'%a'`) could not use the index at all.

**Q7** `COUNT(*)` gives 200 users.

**Q8** `status IN ('active','inactive')` gives 179.

**Q9** `status IN ('suspended','banned')` gives 21. 179 + 21 = 200, so every user has one of the four statuses.

**Q10** `role LIKE 'admin'` returns 2 rows. A `LIKE` with no wildcard works exactly like `=`, so write `role = 'admin'`.

**Q11** `role LIKE 'customer' ORDER BY last_name` returns 177 customers.

> Q9 and Q10 had no `;` at the end in the original notebook. One was added in the conversion.

### Add indexes

**Q12** `CREATE INDEX idx_first_name ON users (first_name);`

**Q13** `CREATE INDEX idx_last_name ON users (last_name);`. Q11's `ORDER BY last_name` can now read rows in index order instead of sorting them. Run `EXPLAIN` on Q11 again to compare.

**Q14** `SHOW INDEX FROM users;` now shows 8 rows. Running Q12 or Q13 a second time fails with *Duplicate key name*; drop an index with `DROP INDEX idx_first_name ON users;`.

> Indexes speed up reads but slow down every `INSERT`/`UPDATE` and use disk space. Add them for columns you actually filter, join or sort on.
