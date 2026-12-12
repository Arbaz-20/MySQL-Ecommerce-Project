/*markdown
# Order Table
Create `orders` and `order_items`, then sort, filter, join to `users` and total the orders.
Run each cell top to bottom. Explanations for every query (Q1, Q2, ...) are in this folder's README.md.
*/

/*markdown
## Create `orders` and `order_items`
*/

-- Q1
use ecommerce;

-- Q2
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

-- Q3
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

-- Q4
show TABLES;

/*markdown
## Browse, sort and filter orders
*/

-- Q5
SELECT * FROM orders limit 10 OFFSET 0;

-- Q6
SELECT (SELECT COUNT(*) FROM users)    AS users,
       (SELECT COUNT(*) FROM products) AS products,
       (SELECT COUNT(*) FROM carts)    AS carts;

-- Q7
SELECT * FROM orders limit 10 OFFSET 0;

-- Q8
SELECT id,order_number,status,payment_status,payment_method,subtotal,total_amount,updated_at FROM orders ORDER BY updated_at limit 20 offset 0;

-- Q9
SELECT id,order_number,status,payment_status,payment_method,subtotal,total_amount,updated_at FROM orders ORDER BY order_number limit 20 offset 0;

-- Q10
SELECT id,order_number,status,payment_status,payment_method,subtotal,total_amount,updated_at FROM orders WHERE status='confirmed' ORDER BY order_number limit 20 offset 0;

-- Q11
SELECT id,order_number,status,payment_status,payment_method,subtotal,total_amount,updated_at FROM orders WHERE payment_status='paid' ORDER BY order_number limit 20 offset 0;

-- Q12
SELECT id, order_number, status, payment_status, total_amount,
       SUM(total_amount) OVER () AS amount_received
FROM orders
WHERE payment_status LIKE 'paid%'
ORDER BY order_number
LIMIT 20 OFFSET 0;

-- Q13
SELECT * FROM orders LIMIT 10 offset 1;

-- Q14
SELECT * FROM orders WHERE user_id='e2f504b6-a48b-43de-86be-bb15811335b1' LIMIT 10 OFFSET 0;

/*markdown
## Joins, window totals and aggregates
*/

-- Q15
SELECT * FROM orders
LEFT JOIN users on orders.user_id=users.id
limit 10 OFFSET 0;

-- Q16
SELECT DISTINCT * FROM orders;

-- Q17
SELECT COUNT(*) FROM orders;

-- Q18
SELECT o.id,o.order_number,o.total_amount,o.status,o.user_id,u.first_name,u.last_name,u.id FROM orders as o
INNER JOIN users as u ON o.user_id=u.id WHERE o.status='delivered';

-- Q19
SELECT o.id,o.order_number,o.total_amount,o.status,o.user_id,u.first_name,u.last_name,u.id,SUM(total_amount) OVER() as total_money FROM orders as o
INNER JOIN users as u ON o.user_id=u.id WHERE o.status='delivered';

-- Q20
SELECT *,
SUM(o.total_amount) OVER() as total_value
FROM orders as o
INNER JOIN users as u on o.user_id=u.id
WHERE u.first_name like '%Navya%' LIMIT 10 OFFSET 0;

-- Q21
SELECT AVG(total_amount) from orders;
