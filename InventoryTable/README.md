# Inventory Table

> Notebook: [`InventoryTable.sql`](InventoryTable.sql). It creates `inventory`, the many-to-many bridge between `products` and `warehouses` that **holds the stock numbers**, and seeds 1,075 rows.

> **Needs `warehouses`.** `inventory.warehouse_id` is a foreign key to `warehouses(id)`, but [WarehouseTable](../WarehouseTable/README.md) is still a placeholder. Create that table (and insert the warehouse ids the seed uses) before running Q2 here.

## What this notebook covers

| Concept | Syntax practiced |
|---------|------------------|
| M:N bridge table | `UNIQUE (warehouse_id, product_id)` = one stock row per product per warehouse |
| Generated column with casts | `CAST(... AS SIGNED)` so subtracting two `UNSIGNED` values can go negative |
| Cascading FKs | `ON DELETE CASCADE` to both parents |
| Seeding | `START TRANSACTION` + 22 multi-row `INSERT`s + `COMMIT` |

## The `inventory` table

| Column | Notes |
|--------|-------|
| `id` | UUID PK |
| `warehouse_id`, `product_id` | FKs to `warehouses` and `products`, both `CASCADE`; unique together |
| `quantity_on_hand`, `quantity_reserved` | `INT UNSIGNED` inputs |
| `quantity_available` | Generated: `on_hand - reserved` |
| `reorder_point`, `reorder_quantity` | When to restock and how much |
| `bin_location` | Aisle-shelf code such as `B-35-4` |
| `last_restocked_at`, `created_at`, `updated_at` | |

Why the `CAST`s: in MySQL, `UNSIGNED - UNSIGNED` stays unsigned, so `5 - 8` raises *BIGINT UNSIGNED value is out of range* instead of returning `-3`. Casting both sides to `SIGNED` first lets an over-reserved product show a negative number.

---

## Query-by-query walkthrough

Every statement below is one cell in [`InventoryTable.sql`](InventoryTable.sql). The `-- Q<n>` comment at the top of each cell matches the number here.

**Q1** `use ecommerce;`

**Q2** `CREATE TABLE inventory (...)`. It needs `products` and `warehouses`.

**Q3** `DESC inventory;` shows 12 columns. `quantity_available` shows `STORED GENERATED` in the `Extra` column.

**Q4** `START TRANSACTION;`. The comments above it note that `quantity_available` is generated and therefore not inserted.

**Q5–Q26** Twenty-two `INSERT INTO inventory ...` statements: 21 × 50 rows + 25 rows = **1,075 rows** (the saved run shows each one succeeding).

**Q27** `COMMIT;`

**Q28** `SELECT COUNT(*) FROM inventory;` gives 1,075.

### Try next

```sql
-- products at or below their reorder point
SELECT product_id, warehouse_id, quantity_available, reorder_point
FROM inventory
WHERE quantity_available <= reorder_point
ORDER BY quantity_available;

-- total stock per product across all warehouses
SELECT product_id, SUM(quantity_available) AS total_available
FROM inventory
GROUP BY product_id
ORDER BY total_available DESC
LIMIT 20;
```
