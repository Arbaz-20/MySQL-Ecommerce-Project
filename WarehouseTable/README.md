# Warehouse Table

> Notebook: [`WarehouseTable.sql`](WarehouseTable.sql). **Placeholder.** The original notebook was empty, so the `.sql` file holds only a heading cell.

[InventoryTable](../InventoryTable/README.md) has a foreign key to `warehouses(id)`, so this table must exist before inventory can be created. The minimum it needs:

```sql
CREATE TABLE warehouses (
    id   CHAR(36)     NOT NULL DEFAULT (UUID()),
    name VARCHAR(255) NOT NULL,
    code VARCHAR(50)  NOT NULL UNIQUE,
    PRIMARY KEY (id)
);
```

The inventory seed rows use these eight warehouse ids, so insert a warehouse for each of them before running the inventory inserts:

```
04f9ec53-e084-4475-a055-8efe33e78548
2e8dfb78-f6aa-4517-be15-8209648d3969
6cca1c25-b9cf-4554-9128-6f9a557e1b35
6f843145-5088-4c61-bf61-f2271c0738d3
731d7681-8e85-475e-bed2-3aa853c157ab
c822f797-d4d2-41db-8ced-6b19a681bb07
edfb8ae0-224e-4088-a0db-d3031f5bb20a
fde56185-e127-4b4b-a8f5-61fa66d66fef
```

When you write the real table, add the cells to `WarehouseTable.sql` (one statement per cell, with a blank line between cells) and document them here with `-- Q<n>` tags, the same way as the other folders.
