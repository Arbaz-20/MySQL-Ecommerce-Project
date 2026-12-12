# Introduction

<p class="lead">This guide walks through the whole MySQL e-commerce project from an empty
server to a working database with 9 tables, about 4,000 rows of seed data, and
around 200 practice queries.</p>

## What the project is

The project models the tables almost every online store needs: **users**, **products**,
**carts** and their items, **orders** and their items, **warehouses**, **inventory** and
**wishlists**. It is written in MySQL 8 and uses UUID primary keys, foreign keys with
explicit delete rules, `ENUM` status columns, generated columns, `CHECK` constraints,
`JSON` columns, indexes, views and transactions.

Every table has its own folder with:

- a **notebook**, `<Name>.sql`, that you open in VS Code with the SQL Notebook extension
  and run one cell at a time;
- a **README.md** that explains each query in the notebook by its `-- Q<n>` number.

This guide collects all of that into one document.

## How to read this guide

1. **Setup** and **Running the notebooks** get MySQL and VS Code ready.
2. **Load order** shows which notebook to run first, because foreign keys need their parent table.
3. **The schema at a glance** shows how the tables connect.
4. **One chapter per table** follows, each on a new page. It covers what the table is for, its
   relationships, its columns, a query-by-query walkthrough of its notebook, and its complete
   `CREATE TABLE` statement.
5. The last chapters cover the **index notebook**, **sample queries**, **resetting**,
   **troubleshooting** and a **glossary**.

## The project at a glance

Each table lives in its own folder with its notebook (`<Name>.sql`) and a
`README.md` that explains **every query** in that notebook (the `-- Q<n>` tag
in each cell matches the numbering in the README):

| Folder | Queries | Creates | Topics |
|--------|---------|---------|--------|
| UsersTable | 20 | `users` (200 rows) | Database setup, UUID keys, ENUMs, `LIKE`, `AND`/`OR`/`NOT`, `UPDATE` |
| ProductTable | 54 | `products` (500 rows) | Vendor FK, composite index, `EXPLAIN`, aggregates, subqueries, views, `ROLLBACK`, `INNER JOIN` |
| CartTable | 50 | `carts` (520), `cart_items` (1,240) | Generated columns, one-active-cart rule, `ALTER TABLE ... ADD CONSTRAINT`, FK audit via `information_schema` |
| OrderTable | 21 | `orders`, `order_items` | `JSON`, `CHECK`, window `SUM() OVER ()`, `LEFT`/`INNER JOIN`, `AVG` |
| WarehouseTable | 0 | (placeholder) | Minimal `warehouses` table that inventory needs |
| InventoryTable | 28 | `inventory` (1,075 rows) | M:N bridge carrying stock, signed generated column |
| WishlistTable | 17 | `wishlists` (516 rows) | M:N bridge with extra link data |
| index | 14 | 2 indexes on `users` | `SHOW INDEX`, `EXPLAIN ANALYZE`, `CREATE INDEX` |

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


# Setup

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

## Install MySQL 8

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

## Install the SQL Notebook extension

1. Open VS Code.
2. Open the **Extensions** sidebar (`Ctrl+Shift+X`).
3. Search for **`SQL Notebook`** (publisher: **cmoog**, id `cmoog.sqlnotebook`).
4. Click **Install**.
5. A **SQL NOTEBOOK** panel appears in the Explorer sidebar. That's where you manage connections.

## Create a database connection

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

## Create the database

The first notebook (UsersTable, Q1) does this for you:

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

## Open a notebook

1. **File → Open Folder…** and select the `MySql Ecommerce Project` folder.
2. In the Explorer, right-click **`UsersTable/UsersTable.sql`**, then **Open With…**, then **SQL Notebook**.
   (A normal double-click opens it as a plain SQL text file, which is also fine for reading.)
3. To always open `.sql` files as notebooks, choose **Configure default editor for `'*.sql'`…** in the same *Open With* menu.


# Running the notebooks

- Each **code cell holds exactly one query**, so run them one at a time.
- Run a cell with the ▶ button to its left, or press **`Ctrl+Enter`**. **`Shift+Enter`** runs the cell and moves to the next one.
- The result table appears directly under the cell.
- The **markdown cells** (section headings) in between only organise the notebook; they don't run.
- Run each notebook **top to bottom**, and the notebooks in the load order below.
- Seed blocks are wrapped in `START TRANSACTION` … `COMMIT` cells. Run the whole block; if an `INSERT` fails, run `ROLLBACK;` before trying again.
- Results are not saved into the `.sql` file. Only the SQL text is stored.

| Shortcut | Action |
|----------|--------|
| `Ctrl+Enter` | Run the current cell |
| `Shift+Enter` | Run the current cell and select the next |
| `Ctrl+/` | Toggle a SQL line comment |
| `Ctrl+S` | Save the notebook (writes the `.sql` file) |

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


# Load order

Foreign keys force a strict order. The first time you set the database up, run
the notebooks **in this sequence**:

| # | Run | Creates | Depends on |
|---|-----|---------|------------|
| 1 | UsersTable (all) | `users` | — |
| 2 | ProductTable (all) | `products` | `users` (vendor FK) |
| 3 | CartTable **Q1–Q5** | `carts`, `cart_items` | `users`, `products` |
| 4 | OrderTable (all) | `orders`, `order_items` | `users`, `products`, `carts` |
| 5 | CartTable **Q6 onwards** | FK `carts → orders` + cart seed data | `orders` |
| 6 | WarehouseTable | `warehouses` (placeholder, see its README) | — |
| 7 | InventoryTable (all) | `inventory` | `products`, `warehouses` |
| 8 | WishlistTable (all) | `wishlists` | `users`, `products` |
| 9 | index (all) | extra indexes on `users` | `users` |

`carts` and `orders` reference each other (`orders.cart_id` and
`carts.converted_order_id`), which is why CartTable is split around OrderTable:
create `carts` first, then `orders` (which points at carts), then add the
`carts → orders` foreign key with `ALTER TABLE` (CartTable Q6).

> The `WarehouseTable` notebook is currently a placeholder. Create a minimal
> `warehouses` table (and the eight warehouse rows the inventory seed uses)
> before running the inventory notebook. See
> WarehouseTable/README.md.
>
> OrderTable has no seed data of its own. Its queries return empty results
> until you insert orders.


# The schema at a glance

The diagram shows the nine tables and how they connect. Read `||--o{` as
**one to many**: one user, many orders. Read `|o--o|` as **zero-or-one to zero-or-one**: a
cart and the order it became are linked only after checkout.

<figure class="diagram"><img src="ERD-overview.svg" alt="Relationship overview"></figure>

## Cardinalities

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

## Full ERD

The next page shows the full entity-relationship diagram with **every column** of every table.
It is a vector image, so zoom in on the PDF to read it. The same diagram is in
`docs/ERD.svg` and `docs/ERD.png`, and its source is `docs/ERD.mmd`.

<div class="full-erd"><img src="ERD.svg" alt="Full ERD with every column"></div>


# Users

<p class="lead">Everyone who uses the store: customers, admins, vendors and support staff. Every other table points back here.</p>

## Relationships

| Link | Foreign key | On delete |
|---|---|---|
| users → products | `products.vendor_id` | `SET NULL` |
| users → carts | `carts.user_id` | `CASCADE` |
| users → orders | `orders.user_id` | `RESTRICT` |
| users → wishlists | `wishlists.user_id` | `CASCADE` |

> Notebook: `UsersTable.sql`. This is the **first notebook to run**. It creates the `ecommerce` database and the `users` table that every other table points at, seeds 200 users, then practices searching and updating them.

## What this notebook covers

| Family | Commands practiced |
|--------|--------------------|
| Navigation | `CREATE DATABASE`, `SHOW DATABASES`, `USE`, `SHOW TABLES`, `DESC` |
| DDL | `CREATE TABLE` with UUID primary key, `ENUM`, unique keys, secondary indexes, soft-delete column |
| DML | Multi-row `INSERT`, `UPDATE ... WHERE id = ...` |
| Filtering | `=`, `LIKE 'prefix%'`, `NOT LIKE`, `AND`, `OR`, `LIMIT ... OFFSET` |

## The `users` table

| Column group | Columns | Notes |
|--------------|---------|-------|
| Identity | `id CHAR(36) DEFAULT (UUID())` | UUID primary key, generated by MySQL if you leave it out |
| Login | `email`, `password_hash`, `phone_number` | `email` and `phone_number` are `UNIQUE` |
| Name | `first_name`, `last_name` | |
| Account state | `role ENUM('customer','admin','vendor','support')`, `status ENUM('active','inactive','suspended','banned')`, `is_email_verified`, `is_phone_verified` | `TINYINT(1)` columns are booleans |
| Auth / security | `email_verification_token`, `password_reset_token`, `password_reset_expires`, `two_factor_enabled`, `last_login_at` | |
| Preferences | `avatar_url`, `date_of_birth`, `preferred_locale`, `currency`, `loyalty_points`, `marketing_opt_in` | |
| Timestamps | `created_at`, `updated_at` (auto-refreshes), `deleted_at` | `deleted_at` = soft delete |

Indexes: `PRIMARY (id)`, `UNIQUE (email)`, `UNIQUE (phone_number)`, plus `idx_users_status`, `idx_users_role`, `idx_users_deleted_at`.


## Query-by-query walkthrough

Every statement below is one cell in `UsersTable.sql`. The `-- Q<n>` comment at the top of each cell matches the number here.

### Create the database

**Q1** `CREATE DATABASE Ecommerce;` creates the schema. Database names are case-insensitive on Windows, so `USE ecommerce` in Q3 finds it. Running it a second time fails with *database exists*; skip it then.

**Q2** `SHOW DATABASES;` lists every schema on the server, so you can confirm `ecommerce` is there.

**Q3** `USE ecommerce;` makes it the default schema for every following cell.

### Create the `users` table

**Q4** `CREATE TABLE users (...)` builds the table described above. `DEFAULT (UUID())` (note the extra brackets) is an *expression default*, which needs MySQL 8.0.13+.

**Q5** `show TABLES;` shows `users` as the only table (saved run: 1 row).

**Q6** `DESC users;` lists the 24 columns with their types, nullability, keys and defaults.

### Seed 200 users

**Q7–Q10** Four `INSERT INTO users (...) VALUES (...), (...), ...;` statements, 50 rows each, 200 users in total. Every row supplies its own UUID, so the ids are stable and the other notebooks can reference them.

> In the saved run this block failed with `Error 1062: Duplicate entry ... for key 'users.PRIMARY'` because the rows had already been inserted once. If you see that error, the data is already there; move on.

### Search users

**Q11** `SELECT * FROM users LIMIT 20 OFFSET 0;` shows the first page of 20 users.

**Q12** `WHERE email='anika.wilson45@yahoo.com'` is an exact match on a unique column, so at most one row comes back (saved run: 1 row). It uses the `uq_users_email` index.

**Q13** `WHERE email LIKE 'anika%'` finds every email that *starts with* `anika` (saved run: 3 rows). A prefix `LIKE` can still use the email index.

**Q14** `WHERE status='inactive' LIMIT 10 OFFSET 1` is the inactive users, skipping the first one. `OFFSET 1` means "start at the 2nd row", not "page 1".

**Q15** Same, for `status='active'`.

**Q16** `first_name='Yusuf' AND last_name='Sharma'`: both conditions must be true (saved run: 1 row).

**Q17** `first_name='Yusuf' OR last_name='Sharma'`: either condition is enough, so you get every Yusuf plus every Sharma (saved run: 5 rows).

**Q18** `first_name NOT LIKE 'yusuf%' AND last_name NOT LIKE 'Sharma%'` excludes both groups. `LIKE` is case-insensitive with the default collation, so `'yusuf%'` also excludes `Yusuf`.

### Update a user

**Q19** `UPDATE users SET phone_number='+919745527412' WHERE id='00d90783-...';` changes one user's phone number. Always keep a `WHERE` on an `UPDATE`; without it every row changes.

**Q20** `SELECT * FROM users WHERE id='00d90783-...';` checks the result.

> In the saved run both Q19 and Q20 matched **0 rows**: no seeded user has that id. An `UPDATE` that matches nothing is not an error. It reports 0 rows affected, so check that count. To try it for real, copy an `id` from Q11 into both cells.

## Complete table definition

Copied from `UsersTable/UsersTable.sql`.

```sql
CREATE TABLE users (
    id              CHAR(36)        NOT NULL DEFAULT (UUID()),
    email           VARCHAR(255)    NOT NULL,
    password_hash   VARCHAR(255)    NOT NULL,
    first_name      VARCHAR(100)    NOT NULL,
    last_name       VARCHAR(100)    NOT NULL,
    phone_number    VARCHAR(20)     DEFAULT NULL,
    -- Account state
    role            ENUM('customer','admin','vendor','support') NOT NULL DEFAULT 'customer',
    status          ENUM('active','inactive','suspended','banned') NOT NULL DEFAULT 'active',
    is_email_verified TINYINT(1)    NOT NULL DEFAULT 0,
    is_phone_verified TINYINT(1)    NOT NULL DEFAULT 0,
    -- Auth / security
    email_verification_token VARCHAR(255) DEFAULT NULL,
    password_reset_token     VARCHAR(255) DEFAULT NULL,
    password_reset_expires   DATETIME     DEFAULT NULL,
    two_factor_enabled       TINYINT(1)   NOT NULL DEFAULT 0,
    last_login_at            DATETIME     DEFAULT NULL,
    -- Preferences / commerce
    avatar_url       VARCHAR(512)   DEFAULT NULL,
    date_of_birth    DATE           DEFAULT NULL,
    preferred_locale VARCHAR(10)    NOT NULL DEFAULT 'en',
    currency         CHAR(3)        NOT NULL DEFAULT 'INR',
    loyalty_points   INT UNSIGNED   NOT NULL DEFAULT 0,
    marketing_opt_in TINYINT(1)     NOT NULL DEFAULT 0,
    -- Timestamps + soft delete
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at      DATETIME        DEFAULT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email),
    UNIQUE KEY uq_users_phone (phone_number),
    KEY idx_users_status (status),
    KEY idx_users_role (role),
    KEY idx_users_deleted_at (deleted_at)
);
```


# Products

<p class="lead">The catalog: what is for sale, at what price, and which vendor sells it.</p>

## Relationships

| Link | Foreign key | On delete |
|---|---|---|
| users → products | `products.vendor_id` | `SET NULL` |
| products → cart_items | `cart_items.product_id` | `CASCADE` |
| products → order_items | `order_items.product_id` | `SET NULL` |
| products → wishlists | `wishlists.product_id` | `CASCADE` |
| products → inventory | `inventory.product_id` | `CASCADE` |

> Notebook: `ProductTable.sql`. Run it **after** UsersTable. It creates the product catalog with a foreign key to the vendor (a row in `users`), seeds 500 products, and then practices filters, a composite index, `EXPLAIN`, aggregates, subqueries, views, a rolled-back transaction and an `INNER JOIN`.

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


## Query-by-query walkthrough

Every statement below is one cell in `ProductTable.sql`. The `-- Q<n>` comment at the top of each cell matches the number here.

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

## Complete table definition

Copied from `ProductTable/ProductTable.sql`.

```sql
CREATE TABLE products (
    id                   CHAR(36)       NOT NULL DEFAULT (UUID()),
    sku                  VARCHAR(64)    NOT NULL,
    name                 VARCHAR(255)   NOT NULL,
    slug                 VARCHAR(280)   NOT NULL,
    short_description    VARCHAR(500)   NULL,
    description          TEXT           NULL,
    price                DECIMAL(10,2)  NOT NULL DEFAULT 0.00,
    compare_at_price     DECIMAL(10,2)  NULL,          -- "was" price for showing discounts
    cost_price           DECIMAL(10,2)  NULL,          -- internal margin tracking
    currency             CHAR(3)        NOT NULL DEFAULT 'USD',
    stock_quantity       INT UNSIGNED   NOT NULL DEFAULT 0,
    low_stock_threshold  INT UNSIGNED   NOT NULL DEFAULT 5,
    weight_grams         INT UNSIGNED   NULL,          -- for shipping calc
    status               ENUM('draft','active','inactive','out_of_stock','archived') NOT NULL DEFAULT 'draft',
    is_featured          TINYINT(1)     NOT NULL DEFAULT 0,
    category_id          CHAR(36)       NULL,
    vendor_id            CHAR(36)       NULL,
    created_at           TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at           TIMESTAMP      NULL,          -- soft delete
    PRIMARY KEY (id),
    UNIQUE KEY uq_products_sku  (sku),
    UNIQUE KEY uq_products_slug (slug),
    KEY idx_products_status   (status),
    KEY idx_products_featured (is_featured),
    KEY idx_products_category (category_id),
    KEY idx_products_vendor   (vendor_id),
    CONSTRAINT fk_products_vendor FOREIGN KEY (vendor_id) REFERENCES users(id) ON DELETE SET NULL ON UPDATE CASCADE
);
```


# Carts and Cart Items

<p class="lead">A shopping cart per user, with one row per product in it. A user can have only one active cart.</p>

## Relationships

| Link | Foreign key | On delete |
|---|---|---|
| users → carts | `carts.user_id` | `CASCADE` |
| carts → cart_items | `cart_items.cart_id` | `CASCADE` |
| products → cart_items | `cart_items.product_id` | `CASCADE` |
| carts ↔ orders | `carts.converted_order_id / orders.cart_id` | `SET NULL` |

> Notebook: `CartTable.sql`. It creates `carts` and `cart_items`, links carts to the order they turned into, lists every foreign key in the schema, then seeds 520 carts and 1,240 cart items.

> **Load order:** `carts` and `orders` point at each other. Run **Q1–Q5** here, then OrderTable Q1–Q4 (which needs `carts`), then come back for **Q6** onwards (which needs `orders`). See the main README.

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


## Query-by-query walkthrough

Every statement below is one cell in `CartTable.sql`. The `-- Q<n>` comment at the top of each cell matches the number here.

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

## Complete table definition

Copied from `CartTable/CartTable.sql`.

```sql
CREATE TABLE carts (
    id              CHAR(36)    NOT NULL DEFAULT (UUID()),
    user_id         CHAR(36)    NOT NULL,
    status          ENUM('active','converted','abandoned','merged') NOT NULL DEFAULT 'active',
    currency        CHAR(3)     NOT NULL DEFAULT 'INR',
    converted_order_id CHAR(36) DEFAULT NULL,        -- filled in at checkout
    created_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    -- only ONE active cart per user; NULLs (non-active) are exempt from the unique check
    is_active_cart  TINYINT GENERATED ALWAYS AS
                    (CASE WHEN status = 'active' THEN 1 ELSE NULL END) STORED,
    PRIMARY KEY (id),
    UNIQUE KEY uq_user_active_cart (user_id, is_active_cart),
    KEY idx_carts_user (user_id),
    KEY idx_carts_status (status),
    CONSTRAINT fk_carts_user
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
```

```sql
CREATE TABLE cart_items (
    id              CHAR(36)    NOT NULL DEFAULT (UUID()),
    cart_id         CHAR(36)    NOT NULL,
    product_id      CHAR(36)    NOT NULL,
    quantity        INT UNSIGNED NOT NULL DEFAULT 1,
    unit_price      DECIMAL(12,2) NOT NULL,           -- price snapshot when added
    line_total      DECIMAL(12,2) GENERATED ALWAYS AS (unit_price * quantity) STORED,
    created_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    -- same product in same cart = one row; re-adding bumps quantity instead of duplicating
    UNIQUE KEY uq_cart_product (cart_id, product_id),
    KEY idx_cart_items_product (product_id),
    CONSTRAINT chk_qty CHECK (quantity > 0),
    CONSTRAINT fk_items_cart
        FOREIGN KEY (cart_id) REFERENCES carts (id) ON DELETE CASCADE,
    CONSTRAINT fk_items_product
        FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
);
```

```sql
ALTER TABLE carts
ADD CONSTRAINT fk_carts_order
    FOREIGN KEY (converted_order_id) REFERENCES orders (id) ON DELETE SET NULL;
```


# Orders and Order Items

<p class="lead">A placed order and its lines. Prices, names and addresses are copied in, so history never changes.</p>

## Relationships

| Link | Foreign key | On delete |
|---|---|---|
| users → orders | `orders.user_id` | `RESTRICT` |
| carts ↔ orders | `orders.cart_id / carts.converted_order_id` | `SET NULL` |
| orders → order_items | `order_items.order_id` | `CASCADE` |
| products → order_items | `order_items.product_id` | `SET NULL` |

> Notebook: `OrderTable.sql`. It creates `orders` and `order_items`, then sorts, filters and joins orders to users, and uses window functions to total them.

> **Load order:** `orders` has a foreign key to `carts`, so run **Q1–Q5 of CartTable** (create `carts`/`cart_items`) before Q2 here. See the main README.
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


## Query-by-query walkthrough

Every statement below is one cell in `OrderTable.sql`. The `-- Q<n>` comment at the top of each cell matches the number here.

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

## Complete table definition

Copied from `OrderTable/OrderTable.sql`.

```sql
CREATE TABLE orders (
    id              CHAR(36)    NOT NULL DEFAULT (UUID()),
    order_number    VARCHAR(32) NOT NULL,              -- human-facing, e.g. ORD-2026-000123 (app-generated)
    user_id         CHAR(36)    NOT NULL,
    cart_id         CHAR(36)    DEFAULT NULL,           -- originating cart, for traceability
    status          ENUM('pending','confirmed','processing','shipped',
                         'delivered','cancelled','refunded','returned')
                    NOT NULL DEFAULT 'pending',
    payment_status  ENUM('pending','authorized','paid','failed',
                         'refunded','partially_refunded')
                    NOT NULL DEFAULT 'pending',
    payment_method  ENUM('card','upi','netbanking','wallet','cod') DEFAULT NULL,
    payment_reference VARCHAR(255) DEFAULT NULL,        -- gateway txn id
    -- Money breakdown (all in `currency`)
    currency        CHAR(3)     NOT NULL DEFAULT 'INR',
    subtotal        DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    discount_amount DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    tax_amount      DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    shipping_amount DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    total_amount    DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    -- Address snapshots (immutable copy at time of order)
    shipping_address JSON        NOT NULL,
    billing_address  JSON        DEFAULT NULL,
    -- Shipping / lifecycle
    tracking_number VARCHAR(100) DEFAULT NULL,
    carrier         VARCHAR(100) DEFAULT NULL,
    customer_note   VARCHAR(1000) DEFAULT NULL,
    placed_at       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    shipped_at      DATETIME    DEFAULT NULL,
    delivered_at    DATETIME    DEFAULT NULL,
    cancelled_at    DATETIME    DEFAULT NULL,
    created_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_orders_number (order_number),
    KEY idx_orders_user (user_id),
    KEY idx_orders_status (status),
    KEY idx_orders_payment_status (payment_status),
    KEY idx_orders_placed_at (placed_at),
    CONSTRAINT chk_totals CHECK (
        subtotal >= 0 AND discount_amount >= 0 AND tax_amount >= 0
        AND shipping_amount >= 0 AND total_amount >= 0
    ),
    CONSTRAINT fk_orders_user
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_orders_cart
        FOREIGN KEY (cart_id) REFERENCES carts (id) ON DELETE SET NULL
);
```

```sql
CREATE TABLE order_items (
    id              CHAR(36)    NOT NULL DEFAULT (UUID()),
    order_id        CHAR(36)    NOT NULL,
    product_id      CHAR(36)    DEFAULT NULL,           -- SET NULL if product later deleted
    -- Product snapshot (preserved even if the catalog changes)
    product_name    VARCHAR(255) NOT NULL,
    product_sku     VARCHAR(100) DEFAULT NULL,
    quantity        INT UNSIGNED NOT NULL DEFAULT 1,
    unit_price      DECIMAL(12,2) NOT NULL,
    discount_amount DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    tax_amount      DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    line_total      DECIMAL(12,2) GENERATED ALWAYS AS
                    (unit_price * quantity - discount_amount + tax_amount) STORED,
    created_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_order_items_order (order_id),
    KEY idx_order_items_product (product_id),
    CONSTRAINT chk_oi_qty CHECK (quantity > 0),
    CONSTRAINT fk_items_order
        FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE,
    CONSTRAINT fk_order_items_product
        FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE SET NULL
);
```


# Warehouses

<p class="lead">Places where stock is kept. The notebook is still a placeholder.</p>

## Relationships

| Link | Foreign key | On delete |
|---|---|---|
| warehouses → inventory | `inventory.warehouse_id` | `CASCADE` |

> Notebook: `WarehouseTable.sql`. **Placeholder.** The original notebook was empty, so the `.sql` file holds only a heading cell.

InventoryTable has a foreign key to `warehouses(id)`, so this table must exist before inventory can be created. The minimum it needs:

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


# Inventory

<p class="lead">How many of each product each warehouse holds: the many-to-many bridge between products and warehouses.</p>

## Relationships

| Link | Foreign key | On delete |
|---|---|---|
| products → inventory | `inventory.product_id` | `CASCADE` |
| warehouses → inventory | `inventory.warehouse_id` | `CASCADE` |

> Notebook: `InventoryTable.sql`. It creates `inventory`, the many-to-many bridge between `products` and `warehouses` that **holds the stock numbers**, and seeds 1,075 rows.

> **Needs `warehouses`.** `inventory.warehouse_id` is a foreign key to `warehouses(id)`, but WarehouseTable is still a placeholder. Create that table (and insert the warehouse ids the seed uses) before running Q2 here.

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


## Query-by-query walkthrough

Every statement below is one cell in `InventoryTable.sql`. The `-- Q<n>` comment at the top of each cell matches the number here.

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

## Complete table definition

Copied from `InventoryTable/InventoryTable.sql`.

```sql
CREATE TABLE inventory (
    id                 CHAR(36)     NOT NULL DEFAULT (UUID()),
    warehouse_id       CHAR(36)     NOT NULL,
    product_id         CHAR(36)     NOT NULL,
    quantity_on_hand   INT UNSIGNED NOT NULL DEFAULT 0,
    quantity_reserved  INT UNSIGNED NOT NULL DEFAULT 0,
    quantity_available INT GENERATED ALWAYS AS
                       (CAST(quantity_on_hand AS SIGNED) - CAST(quantity_reserved AS SIGNED)) STORED,
    reorder_point      INT UNSIGNED NOT NULL DEFAULT 10,
    reorder_quantity   INT UNSIGNED NOT NULL DEFAULT 50,
    bin_location       VARCHAR(30)  DEFAULT NULL,         -- aisle/shelf code
    last_restocked_at  DATETIME     DEFAULT NULL,
    created_at         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
                                    ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    -- one stock record per product per warehouse = the M:N bridge
    UNIQUE KEY uq_inventory_wh_product (warehouse_id, product_id),
    KEY idx_inventory_product (product_id),
    KEY idx_inventory_warehouse (warehouse_id),
    CONSTRAINT fk_inventory_warehouse
        FOREIGN KEY (warehouse_id) REFERENCES warehouses (id) ON DELETE CASCADE,
    CONSTRAINT fk_inventory_product
        FOREIGN KEY (product_id)   REFERENCES products (id)   ON DELETE CASCADE
);
```


# Wishlists

<p class="lead">"Save for later": the many-to-many bridge between users and products.</p>

## Relationships

| Link | Foreign key | On delete |
|---|---|---|
| users → wishlists | `wishlists.user_id` | `CASCADE` |
| products → wishlists | `wishlists.product_id` | `CASCADE` |

> Notebook: `WishlistTable.sql`. It creates `wishlists`, the many-to-many bridge between `users` and `products` ("save for later"), and seeds 516 entries. It needs UsersTable and ProductTable.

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


## Query-by-query walkthrough

Every statement below is one cell in `WishlistTable.sql`. The `-- Q<n>` comment at the top of each cell matches the number here.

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

## Complete table definition

Copied from `WishlistTable/WishlistTable.sql`.

```sql
CREATE TABLE wishlists (
    id                   CHAR(36)     NOT NULL DEFAULT (UUID()),
    user_id              CHAR(36)     NOT NULL,
    product_id           CHAR(36)     NOT NULL,
    priority             ENUM('low','medium','high') NOT NULL DEFAULT 'medium',
    note                 VARCHAR(255) DEFAULT NULL,          -- optional user note
    notify_on_restock    TINYINT(1)   NOT NULL DEFAULT 0,
    notify_on_price_drop TINYINT(1)   NOT NULL DEFAULT 0,
    created_at           DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
                                      ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    -- a user can't save the same product twice
    UNIQUE KEY uq_wishlist_user_product (user_id, product_id),
    KEY idx_wishlist_user (user_id),
    KEY idx_wishlist_product (product_id),
    CONSTRAINT fk_wishlist_user
        FOREIGN KEY (user_id)    REFERENCES users (id)    ON DELETE CASCADE,
    CONSTRAINT fk_wishlist_product
        FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
);
```


# Indexes notebook

<p class="lead">The `index` notebook looks at the indexes on `users`, checks how MySQL runs a
search with `EXPLAIN ANALYZE`, and adds two more indexes.</p>

> Notebook: `index.sql`. Run it after the tables are loaded. It looks at the indexes `users` already has, checks how MySQL runs a prefix search with `EXPLAIN ANALYZE`, and adds two single-column indexes.

## What this notebook covers

| Concept | Syntax practiced |
|---------|------------------|
| Inspecting indexes | `SHOW INDEX FROM` |
| Query plans | `EXPLAIN ANALYZE` (MySQL 8.0.18+) |
| Counting | `COUNT(*)` with `IN (...)` |
| Creating indexes | `CREATE INDEX name ON table (column)` |


## Query-by-query walkthrough

Every statement below is one cell in `index.sql`. The `-- Q<n>` comment at the top of each cell matches the number here.

### Inspect the table

**Q1** `USE ecommerce;`

**Q2** `SHOW TABLES;` lists 9 tables in the saved run.

**Q3** `DESC users;`

**Q4** `SHOW INDEX FROM users;` returns 6 rows in the saved run: `PRIMARY` (id), `uq_users_email`, `uq_users_phone`, `idx_users_status`, `idx_users_role`, `idx_users_deleted_at`. All of them came from the `CREATE TABLE` in UsersTable.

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


# Sample queries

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


# Resetting and troubleshooting

## Resetting the database

To start over from scratch:

```sql
DROP DATABASE ecommerce;
CREATE DATABASE ecommerce;
USE ecommerce;
```

Then re-run the notebooks in the recommended order.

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

## Troubleshooting

**`ERROR 1822: Failed to add the foreign key constraint. Missing index for constraint`**
You ran the notebooks out of order — the referenced table does not exist yet.
Follow the load order.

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
`CREATE TABLE warehouses (...)` snippet shown in the warehouses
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


# Glossary

| Term | Meaning in this project |
|---|---|
| **Primary key (PK)** | The column that uniquely identifies a row. Every table here uses `id CHAR(36)` holding a UUID. |
| **UUID** | A 36-character random id such as `33447f82-4021-4de9-ab17-8834b5367a5c`. `DEFAULT (UUID())` makes MySQL create one. |
| **Foreign key (FK)** | A column that must match a primary key in another table, e.g. `orders.user_id → users.id`. |
| **ON DELETE CASCADE** | Deleting the parent row deletes the child rows too (deleting a cart deletes its items). |
| **ON DELETE SET NULL** | Deleting the parent sets the child's FK column to `NULL` (deleting a product keeps old order lines). |
| **ON DELETE RESTRICT** | Deleting the parent is refused while child rows exist (a user with orders cannot be deleted). |
| **Unique key (UK)** | No two rows may share the value, e.g. `users.email`, or a pair such as `(cart_id, product_id)`. |
| **ENUM** | A column that only accepts the listed values, e.g. `status ENUM('active','inactive',...)`. |
| **Generated column** | A column MySQL computes from other columns, e.g. `line_total = unit_price * quantity`. Never insert into it. |
| **CHECK constraint** | A rule every row must pass, e.g. `quantity > 0`. |
| **Soft delete** | Marking a row deleted with `deleted_at = NOW()` instead of removing it. |
| **Bridge table** | A table that links two others many-to-many: `inventory`, `wishlists`, `cart_items`, `order_items`. |
| **Snapshot column** | A copy of a value at a point in time, e.g. `order_items.product_name`, so later edits don't change history. |
| **Index** | A sorted lookup structure that lets MySQL find rows without reading the whole table. |
| **Covering index** | An index that holds every column a query needs, so the table rows are never read. |
| **EXPLAIN / EXPLAIN ANALYZE** | Shows how MySQL plans to run a query; `ANALYZE` actually runs it and reports timings. |
| **View** | A saved query you can select from like a table. It stores no data. |
| **Transaction** | A group of statements that are saved together (`COMMIT`) or undone together (`ROLLBACK`). |
| **Window function** | An aggregate such as `SUM(...) OVER ()` that adds a total to every row without grouping them. |
| **SQL Notebook** | The VS Code extension that opens a `.sql` file as cells you run one at a time. |

