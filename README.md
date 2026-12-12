# MySQL E-Commerce Database Project

A learning-grade **relational database schema** for a realistic e-commerce
application, built entirely in MySQL. The project models the core tables
that almost every online store needs (users, products, carts, orders,
inventory, warehouses and wishlists) with primary keys, foreign keys,
generated columns, ENUMs, indexes and seed data.

Each table is a plain **`.sql` file** that opens as a notebook in VS Code with
the **SQL Notebook** extension, with **one query per cell**, so you can run the
queries one at a time and see each result table inline. Every folder also has a
`README.md` that explains each query in its notebook.

> **Complete guide (PDF):** [`docs/Ecommerce-Database-Guide.pdf`](docs/Ecommerce-Database-Guide.pdf)
> covers the whole project from start to end in one document: cover page, index with
> page numbers, setup, load order, the ERD, one chapter per table, sample queries,
> troubleshooting and a glossary.

---

## Table of contents

- [What is in this project](#what-is-in-this-project)
- [Prerequisites](#prerequisites)
- [Setup: from zero to a running database](#setup-from-zero-to-a-running-database)
- [How to run the notebooks](#how-to-run-the-notebooks)
- [How the .sql files are structured](#how-the-sql-files-are-structured)
- [Recommended load order](#recommended-load-order)
- [The schema in detail](#the-schema-in-detail)
- [Entity relationships](#entity-relationships)
- [Sample queries you can try](#sample-queries-you-can-try)
- [Resetting the database](#resetting-the-database)
- [Troubleshooting](#troubleshooting)

---

## What is in this project

Each table lives in its own folder with its notebook (`<Name>.sql`) and a
`README.md` that explains **every query** in that notebook (the `-- Q<n>` tag
in each cell matches the numbering in the README):

| Folder | Queries | Creates | Topics |
|--------|---------|---------|--------|
| [UsersTable](UsersTable/README.md) | 20 | `users` (200 rows) | Database setup, UUID keys, ENUMs, `LIKE`, `AND`/`OR`/`NOT`, `UPDATE` |
| [ProductTable](ProductTable/README.md) | 54 | `products` (500 rows) | Vendor FK, composite index, `EXPLAIN`, aggregates, subqueries, views, `ROLLBACK`, `INNER JOIN` |
| [CartTable](CartTable/README.md) | 50 | `carts` (520), `cart_items` (1,240) | Generated columns, one-active-cart rule, `ALTER TABLE ... ADD CONSTRAINT`, FK audit via `information_schema` |
| [OrderTable](OrderTable/README.md) | 21 | `orders`, `order_items` | `JSON`, `CHECK`, window `SUM() OVER ()`, `LEFT`/`INNER JOIN`, `AVG` |
| [WarehouseTable](WarehouseTable/README.md) | 0 | (placeholder) | Minimal `warehouses` table that inventory needs |
| [InventoryTable](InventoryTable/README.md) | 28 | `inventory` (1,075 rows) | M:N bridge carrying stock, signed generated column |
| [WishlistTable](WishlistTable/README.md) | 17 | `wishlists` (516 rows) | M:N bridge with extra link data |
| [index](index/README.md) | 14 | 2 indexes on `users` | `SHOW INDEX`, `EXPLAIN ANALYZE`, `CREATE INDEX` |

```
MySql Ecommerce Project/
├── UsersTable/
│   ├── UsersTable.sql          # open with SQL Notebook
│   └── README.md               # query-by-query explanation
├── ProductTable/ ... WishlistTable/, index/   # same layout
├── docs/
│   ├── Ecommerce-Database-Guide.pdf   # complete project guide (also .html / .md)
│   ├── build-guide.py          # rebuilds the guide: python docs/build-guide.py
│   ├── ERD.mmd                 # full-schema ERD, Mermaid source (every column)
│   ├── ERD.svg                 # rendered diagram (zoomable)
│   ├── ERD.png                 # rendered diagram (image)
│   └── ERD-overview.mmd/.svg   # relationships-only diagram
└── README.md
```

To rebuild the guide after changing a notebook or README (needs `pandoc` and
Google Chrome): `python docs/build-guide.py`.

Each table uses `CHAR(36)` UUIDs as primary keys, soft-delete columns where
appropriate, ENUMs for fixed-value status fields, and foreign-key constraints
with explicit `ON DELETE` behavior.

These notebooks were originally written in the MySQL Shell for VS Code format
(`.mysql-notebook`) and converted to `.sql`. Row counts and errors quoted as
"the saved run" in the folder READMEs come from those original runs. The old
files, with their saved results, are still in the git history (commit `0f59f6c`
and earlier). The conversion:

- dropped the MySQL Shell `\about` cells (they are not SQL);
- split multi-statement cells (`START TRANSACTION; INSERT ...; COMMIT;`) into
  one statement per cell;
- added the missing `;` to three statements (CartTable Q6, index Q9 and Q10);
- kept the `cart_items` seed once. The original CartTable had a second cell
  that re-ran exactly the same inserts.

---

## Prerequisites

| Tool | Purpose | Download |
|------|---------|----------|
| **MySQL Server 8.0+** | The database engine. The schema uses `GENERATED ALWAYS AS ... STORED`, `CHECK` constraints, `JSON` columns and `DEFAULT (UUID())`, which all need 8.0+ | https://dev.mysql.com/downloads/mysql/ |
| **VS Code** | Editor | https://code.visualstudio.com/ |
| **SQL Notebook** extension (by `cmoog`) | Opens `.sql` files as notebooks and runs each cell | VS Code Marketplace |

> Why MySQL 8 specifically: tables use `JSON` (`orders.shipping_address`),
> stored generated columns (`cart_items.line_total`, `inventory.quantity_available`,
> `carts.is_active_cart`) and `CHECK` constraints, none of which work
> reliably on MySQL 5.7 or earlier.

---

## Setup: from zero to a running database

### 1. Install MySQL 8

- **Windows:** download the MySQL Installer from
  <https://dev.mysql.com/downloads/installer/> and pick "Server". Set a root
  password you will remember.
- **macOS:** `brew install mysql` then `brew services start mysql`.
- **Linux:** `sudo apt install mysql-server` (Debian/Ubuntu) or equivalent.

Verify the server is up:

```bash
mysql --version
mysql -u root -p -e "SELECT VERSION();"
```

You should see `8.0.x` or `8.4.x`.

### 2. Install the SQL Notebook extension

1. Open VS Code.
2. Open the **Extensions** sidebar (`Ctrl+Shift+X`).
3. Search for **`SQL Notebook`** (publisher: **cmoog**, id `cmoog.sqlnotebook`).
4. Click **Install**.
5. A **SQL NOTEBOOK** panel appears in the Explorer sidebar. That's where you manage connections.

### 3. Create a database connection

1. In the **SQL NOTEBOOK** panel, click **+** (*New SQL Connection*).
2. Fill in the form:

   | Field | Value |
   |-------|-------|
   | Display name | `Local MySQL` (any label) |
   | Database driver | `mysql` |
   | Host | `localhost` |
   | Port | `3306` |
   | User | `root` |
   | Password | your root password |
   | Database | `ecommerce` (leave empty the very first time, before UsersTable Q1 creates it) |

3. Click **Create**, then click the new connection in the panel to **connect**.

### 4. Create the database

The first notebook ([UsersTable](UsersTable/README.md), Q1) does this for you:

```sql
CREATE DATABASE Ecommerce;
USE ecommerce;
```

If you would rather pre-create it from the CLI:

```sql
CREATE DATABASE IF NOT EXISTS ecommerce
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;
```

### 5. Open a notebook

1. **File → Open Folder…** and select the `MySql Ecommerce Project` folder.
2. In the Explorer, right-click **`UsersTable/UsersTable.sql`**, then **Open With…**, then **SQL Notebook**.
   (A normal double-click opens it as a plain SQL text file, which is also fine for reading.)
3. To always open `.sql` files as notebooks, choose **Configure default editor for `'*.sql'`…** in the same *Open With* menu.

---

## How to run the notebooks

- Each **code cell holds exactly one query**, so run them one at a time.
- Run a cell with the ▶ button to its left, or press **`Ctrl+Enter`**. **`Shift+Enter`** runs the cell and moves to the next one.
- The result table appears directly under the cell.
- The **markdown cells** (section headings) in between only organise the notebook; they don't run.
- Run each notebook **top to bottom**, and the notebooks in the [load order](#recommended-load-order) below.
- Seed blocks are wrapped in `START TRANSACTION` … `COMMIT` cells. Run the whole block; if an `INSERT` fails, run `ROLLBACK;` before trying again.
- Results are not saved into the `.sql` file. Only the SQL text is stored.

| Shortcut | Action |
|----------|--------|
| `Ctrl+Enter` | Run the current cell |
| `Shift+Enter` | Run the current cell and select the next |
| `Ctrl+/` | Toggle a SQL line comment |
| `Ctrl+S` | Save the notebook (writes the `.sql` file) |

---

## How the .sql files are structured

SQL Notebook stores a notebook as an ordinary `.sql` file:

- **A blank line separates cells.** Each query is written with no blank lines inside it, followed by one blank line.
- **Markdown cells** are written as `/*markdown ... */` comments.
- Each code cell starts with a `-- Q<n>` comment that links it to the explanation in that folder's README.

```sql
/*markdown
## Search users
*/

-- Q11
SELECT * FROM users LIMIT 20 OFFSET 0;

-- Q12
SELECT * FROM users WHERE email='anika.wilson45@yahoo.com';
```

Because the file is plain SQL, you can also run it with any other client
(MySQL Workbench, `mysql -u root -p < UsersTable/UsersTable.sql`, etc.).

---

## Recommended load order

Foreign keys force a strict order. The first time you set the database up, run
the notebooks **in this sequence**:

| # | Run | Creates | Depends on |
|---|-----|---------|------------|
| 1 | [UsersTable](UsersTable/README.md) (all) | `users` | — |
| 2 | [ProductTable](ProductTable/README.md) (all) | `products` | `users` (vendor FK) |
| 3 | [CartTable](CartTable/README.md) **Q1–Q5** | `carts`, `cart_items` | `users`, `products` |
| 4 | [OrderTable](OrderTable/README.md) (all) | `orders`, `order_items` | `users`, `products`, `carts` |
| 5 | [CartTable](CartTable/README.md) **Q6 onwards** | FK `carts → orders` + cart seed data | `orders` |
| 6 | [WarehouseTable](WarehouseTable/README.md) | `warehouses` (placeholder, see its README) | — |
| 7 | [InventoryTable](InventoryTable/README.md) (all) | `inventory` | `products`, `warehouses` |
| 8 | [WishlistTable](WishlistTable/README.md) (all) | `wishlists` | `users`, `products` |
| 9 | [index](index/README.md) (all) | extra indexes on `users` | `users` |

`carts` and `orders` reference each other (`orders.cart_id` and
`carts.converted_order_id`), which is why CartTable is split around OrderTable:
create `carts` first, then `orders` (which points at carts), then add the
`carts → orders` foreign key with `ALTER TABLE` (CartTable Q6).

> The `WarehouseTable` notebook is currently a placeholder. Create a minimal
> `warehouses` table (and the eight warehouse rows the inventory seed uses)
> before running the inventory notebook. See
> [WarehouseTable/README.md](WarehouseTable/README.md).
>
> OrderTable has no seed data of its own. Its queries return empty results
> until you insert orders.

---

## The schema in detail

### `users`

The identity table for everyone in the system — customers, admins, vendors,
and support staff.

| Column | Type | Notes |
|--------|------|-------|
| `id` | `CHAR(36)` PK | UUID, default `(UUID())` |
| `email`, `phone_number` | `VARCHAR` | Unique |
| `password_hash` | `VARCHAR(255)` | Bcrypt-shaped placeholder |
| `role` | `ENUM('customer','admin','vendor','support')` | Drives authorization |
| `status` | `ENUM('active','inactive','suspended','banned')` | Account lifecycle |
| `is_email_verified`, `is_phone_verified`, `two_factor_enabled` | `TINYINT(1)` | Booleans |
| `email_verification_token`, `password_reset_token`, `password_reset_expires` | — | Auth flow state |
| `loyalty_points`, `marketing_opt_in`, `preferred_locale`, `currency`, `avatar_url`, `date_of_birth` | — | Commerce / preferences |
| `created_at`, `updated_at`, `deleted_at` | `DATETIME` | Soft-delete pattern |

Indexes: unique on `email` and `phone_number`; secondary on `status`, `role`,
`deleted_at`.

### `products`

The product catalog. Each product can be owned by a vendor (a row in `users`
with `role = 'vendor'`).

Notable columns: `sku` and `slug` (both unique), `price`, `compare_at_price`
(the "was" price for sale displays), `cost_price` (margin tracking),
`stock_quantity` + `low_stock_threshold` (denormalized stock summary; the
real per-warehouse stock lives in `inventory`), `status` ENUM
(`draft/active/inactive/out_of_stock/archived`), and a soft-delete `deleted_at`.

FK: `vendor_id → users(id) ON DELETE SET NULL`.

### `carts` and `cart_items`

A shopping cart with line items.

- `carts.status` is `active / converted / abandoned / merged`.
- A user can only have **one active cart at a time**. This is enforced
  elegantly with a generated column:

  ```sql
  is_active_cart TINYINT GENERATED ALWAYS AS
      (CASE WHEN status = 'active' THEN 1 ELSE NULL END) STORED,
  UNIQUE KEY uq_user_active_cart (user_id, is_active_cart)
  ```

  Because non-active carts have `is_active_cart = NULL`, they are exempt
  from the unique constraint — only the active ones are constrained.

- `cart_items` has a unique `(cart_id, product_id)` pair, so re-adding the
  same product bumps `quantity` instead of duplicating rows.
- `cart_items.line_total` is a stored generated column = `unit_price * quantity`.

### `orders` and `order_items`

Orders are immutable snapshots — once placed, prices and addresses are
captured so changes to products or user addresses do not retroactively
rewrite history.

- `order_number` is a human-facing identifier (e.g. `ORD-2026-000123`)
  generated by your app.
- `status` ENUM covers the full lifecycle:
  `pending / confirmed / processing / shipped / delivered / cancelled / refunded / returned`.
- `payment_status` is tracked separately from order `status` so payment
  state (`authorized`, `paid`, `failed`, `refunded`, etc.) can evolve
  independently.
- Money is split into `subtotal / discount_amount / tax_amount /
  shipping_amount / total_amount`, each `DECIMAL(12,2)`, all guarded by a
  `CHECK` constraint that none can go negative.
- `shipping_address` is a `JSON` column — the full address is snapshotted
  into the order row.
- `order_items.line_total` is a stored generated column =
  `unit_price * quantity - discount_amount + tax_amount`.
- `order_items.product_id` uses `ON DELETE SET NULL` so the order history
  survives a product deletion. The `product_name` / `product_sku` snapshot
  columns keep the line readable even after the FK goes null.

### `warehouses`

Physical (or virtual) stock locations. The notebook ships as a placeholder —
add columns that match your business (name, code, city, country, address,
is_active, etc.). At minimum you need:

```sql
CREATE TABLE warehouses (
    id   CHAR(36) NOT NULL DEFAULT (UUID()),
    name VARCHAR(255) NOT NULL,
    code VARCHAR(50)  NOT NULL UNIQUE,
    PRIMARY KEY (id)
);
```

…before `InventoryTable/InventoryTable.sql` will run.

### `inventory`

The many-to-many bridge between `products` and `warehouses` that **carries
the stock numbers**.

- One row per `(warehouse_id, product_id)` — enforced by a unique key.
- `quantity_on_hand` and `quantity_reserved` are the inputs.
- `quantity_available` is a stored generated column =
  `quantity_on_hand - quantity_reserved`.
- `reorder_point` and `reorder_quantity` drive automated restocking logic.
- `bin_location` is a free-form aisle/shelf code (e.g. `A-04-2`).
- FKs cascade-delete: removing a warehouse or product wipes the
  corresponding inventory rows.

### `wishlists`

The many-to-many bridge between `users` and `products` for "save for later".

- Unique on `(user_id, product_id)` — a user can't add the same product twice.
- `priority` ENUM (`low / medium / high`), optional `note`, and two
  notification flags: `notify_on_restock`, `notify_on_price_drop`.
- Both FKs cascade-delete.

---

## Entity relationships

**Full ERD:** [`docs/ERD.svg`](docs/ERD.svg) (also [`ERD.png`](docs/ERD.png)) shows
every table with **every column**, its type, `PK`/`FK`/`UK` markers, generated
columns, unique pairs and the `ON DELETE` rule on each relationship. Its source
is [`docs/ERD.mmd`](docs/ERD.mmd). If you change a `CREATE TABLE`, edit the
`.mmd` and re-render it (for example with the Mermaid Live Editor or
`npx @mermaid-js/mermaid-cli -i docs/ERD.mmd -o docs/ERD.svg`).

[![Full ERD](docs/ERD.svg)](docs/ERD.svg)

The shorter diagram below is laid out in landscape orientation — users on the left,
the order/cart flow through the middle, and the warehouse/inventory cluster
on the right.

```mermaid
%%{init: {'theme':'neutral', 'er':{'layoutDirection':'LR'}}}%%
erDiagram
    USERS      ||--o{ CARTS       : "places"
    USERS      ||--o{ ORDERS      : "places"
    USERS      ||--o{ WISHLISTS   : "saves"
    USERS      ||--o{ PRODUCTS    : "vendors"

    CARTS      ||--o{ CART_ITEMS  : "contains"
    CARTS      |o--o| ORDERS      : "converts to"

    ORDERS     ||--o{ ORDER_ITEMS : "contains"

    PRODUCTS   ||--o{ CART_ITEMS  : "added as"
    PRODUCTS   ||--o{ ORDER_ITEMS : "sold as"
    PRODUCTS   ||--o{ WISHLISTS   : "wished as"
    PRODUCTS   ||--o{ INVENTORY   : "stocked as"

    WAREHOUSES ||--o{ INVENTORY   : "stores"

    USERS {
        CHAR36   id PK
        VARCHAR  email UK
        VARCHAR  phone_number UK
        ENUM     role
        ENUM     status
        DATETIME deleted_at
    }
    PRODUCTS {
        CHAR36   id PK
        VARCHAR  sku UK
        VARCHAR  slug UK
        DECIMAL  price
        INT      stock_quantity
        ENUM     status
        CHAR36   vendor_id FK
    }
    CARTS {
        CHAR36   id PK
        CHAR36   user_id FK
        ENUM     status
        CHAR36   converted_order_id FK
        TINYINT  is_active_cart "generated"
    }
    CART_ITEMS {
        CHAR36   id PK
        CHAR36   cart_id FK
        CHAR36   product_id FK
        INT      quantity
        DECIMAL  unit_price
        DECIMAL  line_total "generated"
    }
    ORDERS {
        CHAR36   id PK
        VARCHAR  order_number UK
        CHAR36   user_id FK
        CHAR36   cart_id FK
        ENUM     status
        ENUM     payment_status
        DECIMAL  total_amount
        JSON     shipping_address
    }
    ORDER_ITEMS {
        CHAR36   id PK
        CHAR36   order_id FK
        CHAR36   product_id FK
        INT      quantity
        DECIMAL  unit_price
        DECIMAL  line_total "generated"
    }
    WISHLISTS {
        CHAR36   id PK
        CHAR36   user_id FK
        CHAR36   product_id FK
        ENUM     priority
        TINYINT  notify_on_restock
        TINYINT  notify_on_price_drop
    }
    WAREHOUSES {
        CHAR36   id PK
        VARCHAR  name
        VARCHAR  code UK
    }
    INVENTORY {
        CHAR36   id PK
        CHAR36   warehouse_id FK
        CHAR36   product_id FK
        INT      quantity_on_hand
        INT      quantity_reserved
        INT      quantity_available "generated"
        INT      reorder_point
    }
```

> **Crow's-foot notation reminder:** `||--o{` means "one-to-many", `|o--o|`
> means "zero-or-one to zero-or-one" (the cart ↔ order link is optional on
> both sides until checkout creates the order).

### ASCII fallback (landscape)

If the Mermaid block above doesn't render in your viewer, here is the same
diagram in plain ASCII — flowing left → right across the page. The arrow
points from the **child** (foreign-key side) to the **parent** (primary-key
side).

```
   +---------+      +---------+      +--------------+
   |         | 1:N  |         | 1:N  |              |  N:1 (product_id)
   |         |----->|  CARTS  |----->|  CART_ITEMS  |---------+
   |         |      |         |      |              |         |
   |         |      +----+----+      +--------------+         |
   |         |           | 0..1                               |
   |         |           | (cart <--> order link)             |
   |         |           v                                    |
   |         |      +---------+      +--------------+         |   +----------+      +-----------+      +-------------+
   |         | 1:N  |         | 1:N  |              |  N:1    |   |          | 1:N  |           | 1:N  |             |
   |  USERS  |----->| ORDERS  |----->| ORDER_ITEMS  |---------+-->| PRODUCTS |<-----| INVENTORY |<-----| WAREHOUSES  |
   |         |      |         |      |              |             |          |      |           |      |             |
   |         |      +---------+      +--------------+             +----------+      +-----------+      +-------------+
   |         |                                                       ^    ^
   |         | 1:N  +-----------+                                    |    |
   |         |----->| WISHLISTS |------------- N:1 (product_id) -----+    |
   |         |      |           |                                         |
   |         |      +-----------+                                         |
   |         |                                                            |
   |         |--------------- 1:N (vendor_id) ----------------------------+
   +---------+
```

**How to read it (left → right):**

- **Column 1 — `USERS`.** The single source of identity. Every arrow leaving
  this box is `users.id` being referenced as a foreign key somewhere else.
- **Column 2 — what a user creates.** Three parallel rows: their `CARTS`
  (top), their `ORDERS` (middle), their `WISHLISTS` (bottom).
- **Column 3 — line tables.** `CART_ITEMS` lives under a cart;
  `ORDER_ITEMS` lives under an order. Both are bridges that also point
  rightward to a product.
- **Column 4 — `PRODUCTS`.** The catalog. Five arrows converge here:
  vendor (from users), cart_items, order_items, wishlists, and inventory.
- **Columns 5 & 6 — stock side.** `INVENTORY` is the bridge that carries
  per-warehouse stock numbers; `WAREHOUSES` sits at the far right.
- **The vertical link between `CARTS` and `ORDERS`** is the 0..1 ↔ 0..1
  cart-to-order conversion (`carts.converted_order_id` /
  `orders.cart_id`) — created at checkout.

### Cardinalities at a glance

| Parent → Child | Type | FK column | On delete |
|----------------|------|-----------|-----------|
| `users` → `products` | 1 : N | `products.vendor_id` | `SET NULL` |
| `users` → `carts` | 1 : N (active = 1) | `carts.user_id` | `CASCADE` |
| `users` → `orders` | 1 : N | `orders.user_id` | `RESTRICT` |
| `users` → `wishlists` | 1 : N | `wishlists.user_id` | `CASCADE` |
| `carts` → `cart_items` | 1 : N | `cart_items.cart_id` | `CASCADE` |
| `carts` ↔ `orders` | 0..1 : 0..1 | `carts.converted_order_id` / `orders.cart_id` | `SET NULL` |
| `orders` → `order_items` | 1 : N | `order_items.order_id` | `CASCADE` |
| `products` → `cart_items` | 1 : N | `cart_items.product_id` | `CASCADE` |
| `products` → `order_items` | 1 : N | `order_items.product_id` | `SET NULL` |
| `products` → `wishlists` | 1 : N | `wishlists.product_id` | `CASCADE` |
| `products` → `inventory` | 1 : N | `inventory.product_id` | `CASCADE` |
| `warehouses` → `inventory` | 1 : N | `inventory.warehouse_id` | `CASCADE` |

Implied many-to-many relationships (via the bridge tables above):

- `users  M : N  products`  via `wishlists`
- `users  M : N  products`  via `cart_items` (carts in between)
- `users  M : N  products`  via `order_items` (orders in between)
- `products  M : N  warehouses`  via `inventory` (carries stock)

---

## Sample queries you can try

Once everything is loaded, paste these into a query window:

**Top 10 customers by lifetime spend**
```sql
SELECT u.id, u.email,
       SUM(o.total_amount) AS lifetime_spend,
       COUNT(*)            AS orders_count
FROM   users  u
JOIN   orders o ON o.user_id = u.id
WHERE  o.status IN ('delivered','shipped','processing','confirmed')
GROUP  BY u.id, u.email
ORDER  BY lifetime_spend DESC
LIMIT  10;
```

**Products that are out of stock everywhere**
```sql
SELECT p.id, p.sku, p.name
FROM   products p
LEFT JOIN inventory i
       ON i.product_id = p.id AND i.quantity_available > 0
WHERE  i.id IS NULL;
```

**Active carts that have been sitting for more than 7 days (abandoned cart candidates)**
```sql
SELECT c.id, c.user_id, c.updated_at,
       COUNT(ci.id) AS items, SUM(ci.line_total) AS cart_value
FROM   carts c
JOIN   cart_items ci ON ci.cart_id = c.id
WHERE  c.status = 'active'
   AND c.updated_at < (NOW() - INTERVAL 7 DAY)
GROUP  BY c.id, c.user_id, c.updated_at
ORDER  BY cart_value DESC;
```

**Inventory items at or below their reorder point**
```sql
SELECT w.id   AS warehouse_id,
       p.sku, p.name,
       i.quantity_available, i.reorder_point, i.reorder_quantity
FROM   inventory  i
JOIN   products   p ON p.id = i.product_id
JOIN   warehouses w ON w.id = i.warehouse_id
WHERE  i.quantity_available <= i.reorder_point
ORDER  BY i.quantity_available ASC;
```

**Wishlist demand — which products are most-wished-for and how many of those wishers want a restock alert?**
```sql
SELECT p.sku, p.name,
       COUNT(*)                                AS wished_by,
       SUM(w.notify_on_restock)                AS wants_restock_ping,
       SUM(w.notify_on_price_drop)             AS wants_price_drop_ping
FROM   wishlists w
JOIN   products  p ON p.id = w.product_id
GROUP  BY p.id, p.sku, p.name
ORDER  BY wished_by DESC
LIMIT  20;
```

---

## Resetting the database

To start over from scratch:

```sql
DROP DATABASE ecommerce;
CREATE DATABASE ecommerce;
USE ecommerce;
```

Then re-run the notebooks in the [recommended order](#recommended-load-order).

If you only need to wipe the data but keep the schema:

```sql
SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE order_items;
TRUNCATE TABLE orders;
TRUNCATE TABLE cart_items;
TRUNCATE TABLE carts;
TRUNCATE TABLE wishlists;
TRUNCATE TABLE inventory;
TRUNCATE TABLE warehouses;
TRUNCATE TABLE products;
TRUNCATE TABLE users;
SET FOREIGN_KEY_CHECKS = 1;
```

---

## Troubleshooting

**`ERROR 1822: Failed to add the foreign key constraint. Missing index for constraint`**
You ran the notebooks out of order — the referenced table does not exist yet.
Follow the [load order](#recommended-load-order).

**`ERROR 3819: Check constraint is violated`**
The seed `INSERT` includes a row that would make a monetary column negative.
Either fix the row or temporarily disable the check (not recommended in
production):
```sql
SET @@SESSION.check_constraint_checks = 0;
```

**`ERROR 1452: Cannot add or update a child row: a foreign key constraint fails`**
A row references a `user_id` / `product_id` / `warehouse_id` that has not been
inserted yet. Re-run the parent table's notebook first.

**`Table 'ecommerce.warehouses' doesn't exist` while loading inventory**
The `WarehouseTable` notebook is a placeholder. Run the minimal
`CREATE TABLE warehouses (...)` snippet shown in the [warehouses](#warehouses)
section, then re-run the inventory notebook.

**MySQL Workbench shows `Statement is unsafe because it uses a system function that may return a different value on the replication slave.`**
Harmless warning on `DEFAULT (UUID())` when binary logging is on with
statement-based replication. Either ignore, or switch to row-based:
```sql
SET GLOBAL binlog_format = 'ROW';
```

**ENUM values not accepted**
ENUM values are case-sensitive in storage but case-insensitive in comparison.
Use the lowercase value spelled exactly as in the schema (e.g. `'customer'`,
not `'Customer'`).

**`Cannot delete or update a parent row: a foreign key constraint fails`**
Some FKs are `ON DELETE RESTRICT` on purpose (e.g. `orders.user_id`). Soft-delete
the user by setting `users.deleted_at = NOW()` instead of `DELETE`-ing.

---

## License

Educational project — the schema, seed data, and notebooks are free to copy,
fork, and modify.
