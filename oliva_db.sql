-- =====================================================
--  Oliva Restaurant Management System  |  MySQL 8+
--  Sections:
--    1. Create database
--    2. Create tables
--    3. Sample data
--    4. View (order totals)
--    5. Search queries
--    6. Reports (managerial + business)
--    7. Transaction example
-- =====================================================

-- 1. DATABASE -----------------------------------------
DROP DATABASE IF EXISTS oliva_db;
CREATE DATABASE oliva_db CHARACTER SET utf8mb4;
USE oliva_db;

-- 2. TABLES -------------------------------------------
CREATE TABLE customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    phone       VARCHAR(20)  NOT NULL,
    email       VARCHAR(100) UNIQUE
);

CREATE TABLE employees (
    employee_id INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    phone       VARCHAR(20)  NOT NULL,
    role        ENUM('Manager','Chef','Waiter','Host','Bartender') NOT NULL
);

CREATE TABLE dining_tables (
    table_id INT AUTO_INCREMENT PRIMARY KEY,
    capacity INT NOT NULL CHECK (capacity > 0),
    location VARCHAR(50) NOT NULL,
    status   ENUM('Available','Occupied','Reserved') NOT NULL DEFAULT 'Available'
);

CREATE TABLE reservations (
    reservation_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id    INT  NOT NULL,
    table_id       INT  NOT NULL,
    res_date       DATE NOT NULL,
    res_time       TIME NOT NULL,
    party_size     INT  NOT NULL CHECK (party_size > 0),
    status         ENUM('Pending','Confirmed','Seated','Cancelled') NOT NULL DEFAULT 'Pending',
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE,
    FOREIGN KEY (table_id)    REFERENCES dining_tables(table_id)
) AUTO_INCREMENT = 1041;

CREATE TABLE orders (
    order_id    INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NULL,                      -- NULL = walk-in guest
    employee_id INT NOT NULL,
    table_id    INT NOT NULL,
    order_date  DATE NOT NULL,
    order_time  TIME NOT NULL,
    status      ENUM('Pending','Preparing','Completed','Cancelled') NOT NULL DEFAULT 'Pending',
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE SET NULL,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    FOREIGN KEY (table_id)    REFERENCES dining_tables(table_id)
) AUTO_INCREMENT = 2081;

CREATE TABLE menu_items (
    item_id     INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    category    ENUM('Starters','Pasta','Mains','Desserts') NOT NULL,
    description VARCHAR(255),
    price       DECIMAL(8,2) NOT NULL CHECK (price >= 0)
);

CREATE TABLE order_items (
    order_id   INT NOT NULL,
    item_id    INT NOT NULL,
    quantity   INT NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(8,2) NOT NULL,          -- price at the time of the order
    PRIMARY KEY (order_id, item_id),
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (item_id)  REFERENCES menu_items(item_id)
);

CREATE TABLE ingredients (
    ingredient_id INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    stock_qty     DECIMAL(8,2) NOT NULL CHECK (stock_qty >= 0),
    unit          ENUM('kg','L','pieces') NOT NULL,
    expiry_date   DATE NOT NULL
);

CREATE TABLE menu_item_ingredients (
    item_id           INT NOT NULL,
    ingredient_id     INT NOT NULL,
    quantity_required DECIMAL(8,3) NOT NULL CHECK (quantity_required > 0),
    PRIMARY KEY (item_id, ingredient_id),
    FOREIGN KEY (item_id)       REFERENCES menu_items(item_id) ON DELETE CASCADE,
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id)
);

-- 3. SAMPLE DATA --------------------------------------
INSERT INTO customers (name, phone, email) VALUES
('Karim',   '01011223344', 'karim@example.com'),
('Hana',    '01122334455', 'hana@example.com'),
('Ziad',    '01233445566', 'ziad@example.com'),
('Laila',   '01544556677', 'laila@example.com'),
('Tarek',   '01055667788', 'tarek@example.com'),
('Farida',  '01166778899', 'farida@example.com'),
('Omar',    '01277889900', 'omar@example.com');

INSERT INTO employees (name, phone, role) VALUES
('Hossam',  '01088990011', 'Manager'),
('Dina',    '01199001122', 'Chef'),
('Adham',   '01200112233', 'Waiter'),
('Yasmin',  '01511223344', 'Waiter'),
('Sherif',  '01022334455', 'Host'),
('Mona',    '01133445566', 'Waiter'),
('Badr',    '01244556677', 'Bartender');

INSERT INTO dining_tables (capacity, location, status) VALUES
(2, 'Main room', 'Available'),
(4, 'Main room', 'Occupied'),
(2, 'Window',    'Reserved'),
(6, 'Main room', 'Available'),
(4, 'Terrace',   'Occupied'),
(6, 'Terrace',   'Available'),
(4, 'Window',    'Available');

INSERT INTO reservations (customer_id, table_id, res_date, res_time, party_size, status) VALUES
(1, 1, '2026-06-18', '18:00', 2, 'Confirmed'),
(2, 2, '2026-06-18', '18:30', 4, 'Confirmed'),
(3, 3, '2026-06-18', '18:30', 2, 'Seated'),
(4, 4, '2026-06-18', '19:00', 6, 'Confirmed'),
(5, 5, '2026-06-18', '19:30', 3, 'Pending'),
(6, 6, '2026-06-18', '20:00', 2, 'Cancelled'),
(7, 7, '2026-06-18', '20:30', 4, 'Confirmed');

INSERT INTO menu_items (name, category, description, price) VALUES
('Whipped burrata',        'Starters', 'Heirloom tomatoes, basil, aged balsamic', 128.00),
('Silky hummus',           'Starters', 'Chickpeas, tahini, lemon, warm flatbread', 214.00),
('Lemon & ricotta ravioli','Pasta',    'Brown butter, garden sage, parmesan',      128.00),
('Wood-fired sea bass',    'Mains',    'Summer vegetables, olive oil, lemon',      134.00),
('Roasted aubergine',      'Mains',    'Herbed grains, yogurt, pomegranate',       226.00),
('Vanilla panna cotta',    'Desserts', 'Macerated berries, mint',                  212.00),
('Olive oil cake',         'Desserts', 'Citrus glaze, crème fraîche',              252.00);

INSERT INTO ingredients (name, stock_qty, unit, expiry_date) VALUES
('Burrata',              18.0, 'pieces', '2026-06-19'),
('Heirloom tomatoes',    12.5, 'kg',     '2026-06-20'),
('Fresh basil',           0.8, 'kg',     '2026-06-21'),
('Sea bass',              6.2, 'kg',     '2026-06-21'),
('Ricotta',               4.5, 'kg',     '2026-06-23'),
('Extra virgin olive oil',15.0,'L',      '2026-12-18'),
('Arborio rice',         20.0, 'kg',     '2027-06-18');

INSERT INTO menu_item_ingredients (item_id, ingredient_id, quantity_required) VALUES
(1, 1, 1.000), (1, 2, 0.150), (1, 3, 0.010),   -- burrata
(2, 6, 0.020),                                  -- hummus
(3, 5, 0.100), (3, 6, 0.020),                   -- ravioli
(4, 4, 0.250), (4, 6, 0.020),                   -- sea bass
(5, 2, 0.100), (5, 6, 0.020),                   -- aubergine
(6, 5, 0.050),                                  -- panna cotta
(7, 6, 0.050);                                  -- olive oil cake

INSERT INTO orders (customer_id, employee_id, table_id, order_date, order_time, status) VALUES
(1,    3, 2, '2026-06-18', '12:15', 'Completed'),   -- 2081
(2,    4, 4, '2026-06-18', '12:40', 'Completed'),   -- 2082
(NULL, 6, 1, '2026-06-18', '13:10', 'Completed'),   -- 2083
(4,    3, 6, '2026-06-18', '13:45', 'Completed'),   -- 2084
(5,    4, 2, '2026-06-18', '18:10', 'Preparing'),   -- 2085
(6,    6, 5, '2026-06-18', '18:20', 'Preparing'),   -- 2086
(7,    3, 3, '2026-06-18', '18:25', 'Pending');     -- 2087

INSERT INTO order_items (order_id, item_id, quantity, unit_price) VALUES
(2081,1,1,18),(2081,2,1,14),(2081,3,1,28),(2081,6,1,12),(2081,7,1,12),   -- 84
(2082,1,1,18),(2082,3,1,28),(2082,4,2,34),(2082,6,1,12),                 -- 126
(2083,4,2,34),                                                           -- 68
(2084,1,1,18),(2084,3,2,28),(2084,4,2,34),                               -- 142
(2085,2,1,14),(2085,3,2,28),(2085,5,1,26),                               -- 96
(2086,4,1,34),(2086,6,1,12),(2086,7,1,12),                               -- 58
(2087,1,1,18),(2087,2,1,14),(2087,6,1,12);                               -- 44

-- 4. VIEW: order totals (total is calculated, not stored) -----
CREATE VIEW order_totals AS
SELECT o.order_id, o.order_date, o.order_time, o.status,
       o.table_id, o.employee_id, o.customer_id,
       SUM(oi.quantity * oi.unit_price) AS total_amount
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY o.order_id;

-- 5. SEARCH QUERIES (replace the values as needed) ----------
-- Search customer by name
SELECT * FROM customers WHERE name LIKE '%Amelia%';

-- Search employee by name
SELECT * FROM employees WHERE name LIKE '%Priya%';

-- Search menu item by name
SELECT * FROM menu_items WHERE name LIKE '%burrata%';

-- Search ingredient by name
SELECT * FROM ingredients WHERE name LIKE '%basil%';

-- Search reservations by customer name
SELECT r.reservation_id, c.name AS guest, r.res_date, r.res_time, r.party_size, r.status
FROM reservations r JOIN customers c ON c.customer_id = r.customer_id
WHERE c.name LIKE '%Sofia%';

-- Search orders by table
SELECT * FROM order_totals WHERE table_id = 2;

-- 6. REPORTS ------------------------------------------------
-- Managerial 1: total sales (completed orders)
SELECT SUM(total_amount) AS completed_sales
FROM order_totals WHERE status = 'Completed';

-- Managerial 2: sales per day
SELECT order_date, COUNT(*) AS orders_count, SUM(total_amount) AS sales
FROM order_totals WHERE status <> 'Cancelled'
GROUP BY order_date;

-- Managerial 3: best-selling items
SELECT m.name, SUM(oi.quantity) AS sold, SUM(oi.quantity * oi.unit_price) AS revenue
FROM order_items oi JOIN menu_items m ON m.item_id = oi.item_id
GROUP BY m.item_id ORDER BY sold DESC;

-- Business 1: orders served by each employee
SELECT e.name AS employee, e.role, COUNT(o.order_id) AS orders_served
FROM employees e LEFT JOIN orders o ON o.employee_id = e.employee_id
GROUP BY e.employee_id ORDER BY orders_served DESC;

-- Business 2: full details of every order
SELECT o.order_id, d.table_id, e.name AS served_by, m.name AS item,
       oi.quantity, oi.unit_price, (oi.quantity * oi.unit_price) AS line_total
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
JOIN menu_items m   ON m.item_id = oi.item_id
JOIN employees e    ON e.employee_id = o.employee_id
JOIN dining_tables d ON d.table_id = o.table_id
ORDER BY o.order_id;

-- Business 3: reservations of the day with guest names
SELECT r.reservation_id, c.name AS guest, r.res_time, r.party_size, r.table_id, r.status
FROM reservations r JOIN customers c ON c.customer_id = r.customer_id
WHERE r.res_date = '2026-06-18' ORDER BY r.res_time;

-- Business 4: ingredients expiring within 2 days
SELECT name, stock_qty, unit, expiry_date
FROM ingredients
WHERE expiry_date <= DATE_ADD('2026-06-18', INTERVAL 2 DAY)
ORDER BY expiry_date;

-- Business 5: customers and how many visits (orders) each made
SELECT c.name, COUNT(o.order_id) AS orders_count
FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id;

-- 7. TRANSACTION EXAMPLE: place a new order safely ----------
START TRANSACTION;
  INSERT INTO orders (customer_id, employee_id, table_id, order_date, order_time, status)
  VALUES (3, 4, 7, '2026-06-18', '20:45', 'Pending');
  SET @new_order = LAST_INSERT_ID();
  INSERT INTO order_items (order_id, item_id, quantity, unit_price)
  SELECT @new_order, item_id, 2, price FROM menu_items WHERE item_id = 3;
COMMIT;

-- Update / delete examples
UPDATE orders SET status = 'Completed' WHERE order_id = 2085;
DELETE FROM orders WHERE order_id = @new_order;