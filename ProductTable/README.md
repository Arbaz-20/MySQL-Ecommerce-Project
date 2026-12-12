# Product Table

> Notebook: [`ProductTable.sql`](ProductTable.sql). Run it **after** [UsersTable](../UsersTable/README.md). It creates the product catalog with a foreign key to the vendor (a row in `users`), seeds 500 products, and then practices filters, a composite index, `EXPLAIN`, aggregates, subqueries, views, a rolled-back transaction and an `INNER JOIN`.

## What this notebook covers

| Concept | Syntax practiced |
|---------|------------------|
| Table design | `DECIMAL(10,2)` money, `ENUM` status, `UNIQUE` sku/slug, `FOREIGN KEY ... ON DELETE SET NULL ON UPDATE CASCADE` |
| Seeding | `START TRANSACTION` + 10 multi-row `INSERT`s + `COMMIT` |
| Filtering and sorting | `WHERE`, `>=`, `LIKE 'wo%'`, `ORDER BY ... ASC/DESC`, `LIMIT ... OFFSET` |
| Indexes | `CREATE INDEX` (composite), `SHOW INDEX`, `EXPLAIN` |
| Aggregates | `COUNT`, `MAX`, `MIN`, `GROUP BY ... HAVING` |
| Subqueries | `WHERE price IN (SELECT MAX(price) ...)` |
| Views | `CREATE VIEW`, `ALTER VIEW`, `DROP VIEW` |
| Transactions | `START TRANSACTION`, `UPDATE`, `ROLLBACK` |
| Joins | `products INNER JOIN users` on `vendor_id` |

## The `products` table

| Column | Type | Notes |
|--------|------|-------|
| `id` | `CHAR(36)` PK | UUID |
| `sku`, `slug` | `VARCHAR` | Both `UNIQUE` |
| `name`, `short_description`, `description` | `VARCHAR` / `TEXT` | |
| `price`, `compare_at_price`, `cost_price` | `DECIMAL(10,2)` | Selling price, "was" price, internal cost |
| `currency` | `CHAR(3)` | Default `'USD'` |
| `stock_quantity`, `low_stock_threshold`, `weight_grams` | `INT UNSIGNED` | |
| `status` | `ENUM('draft','active','inactive','out_of_stock','archived')` | Default `'draft'` |
| `is_featured` | `TINYINT(1)` | |
| `category_id` | `CHAR(36)` | Always `NULL` for now (no categories table yet) |
| `vendor_id` | `CHAR(36)` FK → `users(id)` | `ON DELETE SET NULL`: deleting a vendor keeps the product |
| `created_at`, `updated_at`, `deleted_at` | `TIMESTAMP` | Soft delete |

---

## Query-by-query walkthrough

Every statement below is one cell in [`ProductTable.sql`](ProductTable.sql). The `-- Q<n>` comment at the top of each cell matches the number here.

### Connect and look around

**Q1** `USE ecommerce;` selects the schema.

**Q2** `SHOW TABLES;` lists the tables that already exist.

**Q3** `DESC users;` looks at `users` before referencing it, because the FK column `vendor_id` must have the same type as `users.id` (`CHAR(36)`).

### Create the `products` table

**Q4** `CREATE TABLE products (...)`. The FK `fk_products_vendor` only works because `users` already exists. Run this before UsersTable and you get *Failed to open the referenced table 'users'*.

**Q5** `SHOW TABLES;` now shows `products` and `users`.

**Q6** `DESC products;` shows the 20 columns.

### Seed 500 products

**Q7** `START TRANSACTION;` opens a transaction, so the 500 rows are saved all together or not at all. The comment lines above it come from the seed file: `vendor_id` points at real users with `role='vendor'`, and `category_id` is left `NULL`.

**Q8–Q17** Ten `INSERT INTO products (...) VALUES ...;` statements, 50 rows each (saved run: `50 rows affected` ×10).

**Q18** `COMMIT;` makes the inserts permanent and visible to other sessions.

> Run Q7 to Q18 as one block. If one `INSERT` fails, run `ROLLBACK;` and fix the problem before you start again.

### Browse and filter

**Q19** `SELECT * FROM products;` returns all 500 rows.

**Q20** `DESC products;` is the same as Q6.

**Q21** `ORDER BY name ASC LIMIT 20 OFFSET 0` is the first 20 products alphabetically.

**Q22** `WHERE status='draft' LIMIT 10` returns 10 draft products.

**Q23** Selecting only `id,name,status,slug,price,stock_quantity` (a projection) is lighter than `SELECT *` because the long `description` text is skipped.

**Q24 / Q25** The same projection filtered to `status='active'` and `status='inactive'`.

**Q26** `WHERE price >= 80 ORDER BY name DESC LIMIT 100` filters, sorts Z→A and takes 100 rows.

### Composite index and EXPLAIN

**Q27** `CREATE INDEX idx_product_table ON products(name,slug,price,status);` creates **one** index over four columns. Column order matters: it helps queries that filter or sort on `name` first (the "leftmost prefix" rule).

**Q28** `SHOW INDEX FROM products;` lists every index, one row per indexed column (saved run: 11 rows, with the four rows of `idx_product_table` at `Seq_in_index` 1–4).

**Q29** `WHERE name LIKE 'wo%' ORDER BY name DESC LIMIT 30` finds products whose name starts with "wo" (saved run: 10 rows).

**Q30** `EXPLAIN` on Q29. Saved run: `type = range`, `key = idx_product_table`, `Extra = Using where; Backward index scan; Using index`. That means:
- **range**: MySQL jumps to the `wo…` part of the index instead of reading the whole table.
- **Backward index scan**: `ORDER BY name DESC` is served by reading the index in reverse, so no sort step is needed.
- **Using index**: every selected column (`id`, `name`, `status`, `price`) is in the index (InnoDB secondary indexes also carry the primary key `id`), so the table rows are never read. This is a *covering index*.

**Q31** `DESC products;` shows `name` now marked `MUL` in the `Key` column.

**Q32** Q29 plus `vendor_id`. `vendor_id` is not in `idx_product_table`, so this version can no longer be covered by the index alone. Run `EXPLAIN` on it and compare.

### Aggregates and subqueries

**Q33** `SELECT COUNT(*) AS product_count` gives 500.

**Q34** `MAX(price)` gives 591.39.

**Q35** `MAX(weight_grams)` gives 7997. The alias still says `highest_price_product` (copy-paste leftover), so the column label is misleading.

**Q36** `WHERE price IN (SELECT MAX(price) FROM products)` uses a subquery to return the **whole row** of the most expensive product (Premium Earbuds). An aggregate alone cannot tell you which row it came from.

**Q37** `WHERE id IN ('...','...')` looks up two products by id (saved run: 2 rows).

**Q38** Same idea as Q36 for the heaviest product.

**Q39** `MIN(price)` gives 4.51.

**Q40** The cheapest product's row (Annotated Notebook, 4.51).

**Q41** `GROUP BY status HAVING COUNT(*) > 1` lists the statuses used by more than one product (saved run: all 5). `HAVING` filters groups; `WHERE` filters rows.

**Q42** Products whose status is in the list of statuses with more than 30 products.

**Q43** `WHERE name IN (SELECT name FROM products GROUP BY name HAVING name LIKE 'linen%')` returns the Linen products. It works, but `HAVING` is the wrong tool here: plain `WHERE name LIKE 'linen%'` gives the same rows without a subquery.

### Views

**Q44** `CREATE VIEW product_view AS SELECT * FROM products WHERE status IN ('draft','active');` saves the query under a name. A view stores no data, only the query.

**Q45** `SELECT * FROM product_view;` (saved run: 411 rows).

**Q46** `ALTER VIEW` replaces the definition with active/inactive products, `LIMIT 50`.

**Q47** The view now returns 50 rows.

**Q48** `DROP VIEW product_view;` removes the view. The products table is untouched.

### Transaction with ROLLBACK

**Q49** `START TRANSACTION;`

**Q50** `UPDATE products SET status='draft';` has **no `WHERE`**, so every product changes (saved run: 427 rows affected; the other 73 were already `draft`).

**Q51** `SELECT` shows every product as `draft`, but only inside this session.

**Q52** `ROLLBACK;` undoes Q50 completely. This is the safe way to try a risky change. Run Q49 to Q52 in order; if you skip Q49, the `UPDATE` is committed immediately.

### Join products to their vendors

**Q53** The first 10 products with their `vendor_id`.

**Q54** `products AS p INNER JOIN users AS u ON p.vendor_id = u.id` adds each vendor's name and email next to the product (saved run: 50 rows). `INNER JOIN` drops products whose `vendor_id` is `NULL`. Selecting `u.password_hash` here is only for practice; never return it in a real API.
