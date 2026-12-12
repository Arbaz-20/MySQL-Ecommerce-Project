/*markdown
# Indexes on `users`
Inspect the indexes on `users`, run a few queries with EXPLAIN ANALYZE, then add single-column indexes.
Run each cell top to bottom. Explanations for every query (Q1, Q2, ...) are in this folder's README.md.
*/

/*markdown
## Inspect the table
*/

-- Q1
USE ecommerce;

-- Q2
SHOW TABLES;

-- Q3
DESC users;

-- Q4
SHOW INDEX FROM users;

/*markdown
## Query and EXPLAIN ANALYZE
*/

-- Q5
SELECT * FROM users where email LIKE 'a%' ORDER BY id ASC;

-- Q6
EXPLAIN ANALYZE SELECT * FROM users where email LIKE 'a%' ORDER BY id ASC;

-- Q7
SELECT COUNT(*) FROM users;

-- Q8
SELECT COUNT(*) FROM users WHERE status IN ('active','inactive');

-- Q9
SELECT COUNT(*) FROM users WHERE status IN ('suspended','banned');

-- Q10
SELECT * FROM users WHERE role LIKE 'admin';

-- Q11
SELECT * FROM users WHERE role LIKE 'customer' ORDER BY last_name ASC;

/*markdown
## Add indexes
*/

-- Q12
CREATE INDEX idx_first_name ON users (first_name);

-- Q13
CREATE INDEX idx_last_name ON users (last_name);

-- Q14
SHOW INDEX FROM users;
