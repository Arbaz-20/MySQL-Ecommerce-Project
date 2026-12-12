# Wishlist Table

> Notebook: [`WishlistTable.sql`](WishlistTable.sql). It creates `wishlists`, the many-to-many bridge between `users` and `products` ("save for later"), and seeds 516 entries. It needs [UsersTable](../UsersTable/README.md) and [ProductTable](../ProductTable/README.md).

## What this notebook covers

| Concept | Syntax practiced |
|---------|------------------|
| M:N bridge table | Two FKs + `UNIQUE (user_id, product_id)` |
| Extra data on the link | `priority` ENUM, `note`, notification flags |
| Seeding | `START TRANSACTION` + 11 multi-row `INSERT`s + `COMMIT` |

## The `wishlists` table

| Column | Notes |
|--------|-------|
| `id` | UUID PK |
| `user_id` → `users`, `product_id` → `products` | Both `ON DELETE CASCADE` |
| `priority` | `ENUM('low','medium','high')`, default `medium` |
| `note` | Optional, e.g. `'Birthday gift idea'` |
| `notify_on_restock`, `notify_on_price_drop` | `TINYINT(1)` flags |
| `created_at`, `updated_at` | |

`UNIQUE KEY uq_wishlist_user_product (user_id, product_id)` stops a user from saving the same product twice. Inserting a duplicate fails with error 1062.

---

## Query-by-query walkthrough

Every statement below is one cell in [`WishlistTable.sql`](WishlistTable.sql). The `-- Q<n>` comment at the top of each cell matches the number here.

**Q1** `use ecommerce;`

**Q2** `CREATE TABLE wishlists (...)`.

**Q3** `DESC wishlists;` shows 9 columns.

**Q4** `START TRANSACTION;`

**Q5–Q15** Eleven `INSERT INTO wishlists ...` statements: 10 × 50 + 16 = **516 rows**. These inserts supply `created_at` themselves, so the wishlist dates are spread over 2025–2026 instead of all being "now".

**Q16** `COMMIT;`

**Q17** `SELECT * FROM wishlists;` returns 516 rows in the saved run.

### Try next

```sql
-- most-wished-for products
SELECT p.name, COUNT(*) AS wished_by,
       SUM(w.notify_on_price_drop) AS wants_price_alert
FROM wishlists w
JOIN products p ON p.id = w.product_id
GROUP BY p.id, p.name
ORDER BY wished_by DESC
LIMIT 10;
```
