# Cart Table

> Notebook: [`CartTable.sql`](CartTable.sql). It creates `carts` and `cart_items`, links carts to the order they turned into, lists every foreign key in the schema, then seeds 520 carts and 1,240 cart items.

> **Load order:** `carts` and `orders` point at each other. Run **Q1–Q5** here, then [OrderTable](../OrderTable/README.md) Q1–Q4 (which needs `carts`), then come back for **Q6** onwards (which needs `orders`). See the [main README](../README.md#recommended-load-order).

## What this notebook covers

| Concept | Syntax practiced |
|---------|------------------|
| Generated columns | `GENERATED ALWAYS AS (...) STORED` |
| "One active cart per user" | A unique key over a generated column that is `NULL` for non-active carts |
| Constraints | `CHECK (quantity > 0)`, composite `UNIQUE (cart_id, product_id)` |
| Adding a FK later | `ALTER TABLE ... ADD CONSTRAINT ... FOREIGN KEY` |
| Schema introspection | `information_schema.KEY_COLUMN_USAGE` joined to `REFERENTIAL_CONSTRAINTS` |
| Seeding | `START TRANSACTION` + 36 multi-row `INSERT`s + `COMMIT` |

## The tables

**`carts`**: `id`, `user_id` → `users` (`CASCADE`), `status ENUM('active','converted','abandoned','merged')`, `currency`, `converted_order_id` → `orders` (`SET NULL`, added in Q6), timestamps, and:

```sql
is_active_cart TINYINT GENERATED ALWAYS AS
    (CASE WHEN status = 'active' THEN 1 ELSE NULL END) STORED,
UNIQUE KEY uq_user_active_cart (user_id, is_active_cart)
```

A unique index allows any number of `NULL`s, so a user can have many abandoned, converted or merged carts (`NULL`) but only **one** active cart (`1`).

**`cart_items`**: `cart_id` → `carts` (`CASCADE`), `product_id` → `products` (`CASCADE`), `quantity` (`CHECK > 0`), `unit_price` (the price when the item was added), and `line_total = unit_price * quantity` (generated). `UNIQUE (cart_id, product_id)` means adding the same product again should raise `quantity`, not add a second row.

---

## Query-by-query walkthrough

Every statement below is one cell in [`CartTable.sql`](CartTable.sql). The `-- Q<n>` comment at the top of each cell matches the number here.

### Create `carts` and `cart_items`

**Q1** `use ecommerce;`

**Q2** `CREATE TABLE carts (...)`. It needs `users`.

**Q3** `CREATE TABLE cart_items (...)`. It needs `carts` and `products`.

**Q4 / Q5** `SHOW TABLES;` twice (the same check run again).

### Link carts to orders and list every foreign key

**Q6** `ALTER TABLE carts ADD CONSTRAINT fk_carts_order FOREIGN KEY (converted_order_id) REFERENCES orders (id) ON DELETE SET NULL;` The FK is added afterwards because `orders` must exist first, and `orders` itself needs `carts`. Creating one table, then the other, then adding the second link is the standard way out of a circular reference.

> The original notebook cell had no `;` at the end. One was added in the conversion so the file also runs in plain `mysql`.

**Q7** `DESC orders;` checks that the referenced column `orders.id` is `CHAR(36)`.

**Q8** Lists every foreign key in the current database: table, column, constraint name, the table and column it points at, and its `ON UPDATE` / `ON DELETE` rules (saved run: 9 rows). `KEY_COLUMN_USAGE` holds the columns; `REFERENTIAL_CONSTRAINTS` holds the rules. They join on constraint name + schema. Keep this query; it is the quickest way to audit relationships.

### Seed carts and cart items

**Q9** `START TRANSACTION;`. The comments above it note that the generated columns (`is_active_cart`, `line_total`) are left out of the inserts, because MySQL computes them.

**Q10–Q20** Eleven `INSERT INTO carts ...` statements: 520 carts.

**Q21–Q45** Twenty-five `INSERT INTO cart_items ...` statements: 1,240 items.

**Q46** `COMMIT;`

> **Saved-run notes.**
> - The first time this block ran in the saved session it stopped at `Error 1062: Duplicate entry ... for key 'carts.PRIMARY'` (the carts were already there). The `cart_items` inserts were then run again in a second cell, which stopped at `Error 1452: Cannot add or update a child row ... fk_items_cart` after 450 items, because some items pointed at carts that had not been inserted.
> - That second cell was an exact copy of Q21–Q45, so the conversion keeps the inserts **once**. The original is still in the git history.
> - On a fresh database, with users and products loaded, Q9–Q46 run cleanly. If you hit 1452, load the parent rows first.

### Check the data

**Q47** `SELECT * FROM cart_items;`. `line_total` is filled in even though no insert supplied it.

**Q48 / Q49** `SELECT * FROM carts;` (the same check twice). Look at `is_active_cart`: `1` for active carts and `NULL` for every other status.

**Q50** `SELECT * FROM cart_items;` again.
