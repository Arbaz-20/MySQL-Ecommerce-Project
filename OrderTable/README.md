# Order Table

> Notebook: [`OrderTable.sql`](OrderTable.sql). It creates `orders` and `order_items`, then sorts, filters and joins orders to users, and uses window functions to total them.

> **Load order:** `orders` has a foreign key to `carts`, so run **Q1–Q5 of [CartTable](../CartTable/README.md)** (create `carts`/`cart_items`) before Q2 here. See the [main README](../README.md#recommended-load-order).
>
> **No seed data in this notebook.** In the saved run the `orders` table already held 100 orders (loaded outside the notebooks), and the result counts below come from that data. On a fresh database Q5 onwards return empty results until you insert orders.

## What this notebook covers

| Concept | Syntax practiced |
|---------|------------------|
| Table design | `ENUM` lifecycles, `DECIMAL(12,2)` money, `JSON` address snapshot, `CHECK` constraint, stored generated column |
| Foreign keys | `ON DELETE RESTRICT`, `ON DELETE SET NULL`, `ON DELETE CASCADE` |
| Sorting / paging | `ORDER BY`, `LIMIT ... OFFSET` |
| Window function | `SUM(total_amount) OVER ()` |
| Joins | `LEFT JOIN`, `INNER JOIN` with aliases |
| Aggregates | `COUNT(*)`, `AVG()`, scalar subqueries |

## The tables

**`orders`**: one row per checkout.

| Column group | Columns | Notes |
|--------------|---------|-------|
| Identity | `id` (UUID PK), `order_number` (`UNIQUE`, e.g. `ORD-2026-000094`) | |
| Links | `user_id` → `users` (`RESTRICT`), `cart_id` → `carts` (`SET NULL`) | You cannot delete a user who has orders |
| Lifecycle | `status` (`pending` … `returned`), `payment_status` (`pending` … `partially_refunded`), `payment_method` (`card/upi/netbanking/wallet/cod`), `payment_reference` | Order and payment status are separate |
| Money | `currency`, `subtotal`, `discount_amount`, `tax_amount`, `shipping_amount`, `total_amount` | `chk_totals` rejects negative amounts |
| Address snapshot | `shipping_address JSON NOT NULL`, `billing_address JSON` | A copy at order time, so later address edits don't rewrite history |
| Shipping | `tracking_number`, `carrier`, `customer_note`, `placed_at`, `shipped_at`, `delivered_at`, `cancelled_at` | |

**`order_items`**: one row per product in an order. It stores a snapshot of `product_name` / `product_sku` / `unit_price`, and `line_total` is generated as `unit_price * quantity - discount_amount + tax_amount`. `product_id` is `SET NULL` on product delete, so old orders survive; `order_id` is `CASCADE`.

---

## Query-by-query walkthrough

Every statement below is one cell in [`OrderTable.sql`](OrderTable.sql). The `-- Q<n>` comment at the top of each cell matches the number here.

### Create `orders` and `order_items`

**Q1** `use ecommerce;`

**Q2** `CREATE TABLE orders (...)`. It fails with a foreign-key error if `carts` does not exist yet (see load order above).

**Q3** `CREATE TABLE order_items (...)`. `line_total ... GENERATED ALWAYS AS (...) STORED` is computed by MySQL. Never insert a value into it.

**Q4** `show TABLES;`

### Browse, sort and filter orders

**Q5** `SELECT * FROM orders limit 10 OFFSET 0;` is the first page of orders.

**Q6** Three scalar subqueries in one `SELECT` count users, products and carts side by side (saved run: 199 / 500 / 200). This is a quick way to check that seeding worked.

**Q7** Same as Q5.

**Q8** Selected columns, `ORDER BY updated_at`: the oldest-updated orders first.

**Q9** `ORDER BY order_number` sorts by the human-facing number.

**Q10** `WHERE status='confirmed'` (saved run: 12 rows).

**Q11** `WHERE payment_status='paid'` (saved run: the first 20).

**Q12** `SUM(total_amount) OVER () AS amount_received` is a **window function**. Unlike `SUM()` with `GROUP BY`, it keeps every row and adds the grand total of all matching rows as an extra column. `OVER ()` with empty brackets means "the whole result set". The total is computed **before** `LIMIT`, so it covers every paid order, not just the 20 shown.

**Q13** `LIMIT 10 offset 1` skips the first row.

**Q14** `WHERE user_id='e2f504b6-...'` shows all orders for one user (saved run: 1 order, `ORD-2026-000094`).

### Joins, window totals and aggregates

**Q15** `orders LEFT JOIN users ON orders.user_id = users.id` keeps every order, even one without a matching user. With `SELECT *` both tables' `id`, `status`, `currency`, `created_at` columns appear, which is confusing. Prefer aliases and named columns, as in Q18.

**Q16** `SELECT DISTINCT * FROM orders;` returns 100 rows. Every row already has a unique `id`, so `DISTINCT *` removes nothing and only adds work.

**Q17** `COUNT(*)` gives 100.

**Q18** `orders AS o INNER JOIN users AS u ... WHERE o.status='delivered'` returns the delivered orders with the customer's name (saved run: 36 rows).

**Q19** Q18 plus `SUM(total_amount) OVER() AS total_money`, which puts the revenue from delivered orders on every row.

**Q20** `WHERE u.first_name LIKE '%Navya%'` returns all orders by customers named Navya plus their combined value (saved run: 3 rows). A leading `%` cannot use an index, so MySQL scans the table.

**Q21** `AVG(total_amount)` gives 604.51 in the saved run.
