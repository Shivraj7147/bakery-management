-- =====================================================================
--  Online Bakery Management System - MySQL Schema
--  Engine: InnoDB | Charset: utf8mb4 | MySQL 8.0+
--  Run:  mysql -u root -p < schema.sql
-- =====================================================================

DROP DATABASE IF EXISTS bakery_db;
CREATE DATABASE bakery_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE bakery_db;

-- ---------------------------------------------------------------------
-- 1. USERS  (customers and admins share one table, separated by role)
-- ---------------------------------------------------------------------
CREATE TABLE users (
    user_id        INT AUTO_INCREMENT PRIMARY KEY,
    full_name      VARCHAR(100)  NOT NULL,
    email          VARCHAR(120)  NOT NULL UNIQUE,
    password_hash  VARCHAR(255)  NOT NULL,
    phone          VARCHAR(20),
    address        VARCHAR(255),
    role           ENUM('customer','admin') NOT NULL DEFAULT 'customer',
    created_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 2. CATEGORIES  (Cakes, Breads, Pastries, ...)
-- ---------------------------------------------------------------------
CREATE TABLE categories (
    category_id    INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(60)   NOT NULL UNIQUE,
    description    VARCHAR(255)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 3. PRODUCTS
-- ---------------------------------------------------------------------
CREATE TABLE products (
    product_id     INT AUTO_INCREMENT PRIMARY KEY,
    category_id    INT           NOT NULL,
    name           VARCHAR(100)  NOT NULL,
    description    TEXT,
    price          DECIMAL(8,2)  NOT NULL CHECK (price >= 0),
    stock_qty      INT           NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    image_url      VARCHAR(255),
    is_available   TINYINT(1)    NOT NULL DEFAULT 1,
    created_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_products_category
        FOREIGN KEY (category_id) REFERENCES categories(category_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_products_category (category_id),
    INDEX idx_products_available (is_available)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 4. INGREDIENTS  (raw material inventory)
-- ---------------------------------------------------------------------
CREATE TABLE ingredients (
    ingredient_id  INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(80)   NOT NULL UNIQUE,
    unit           VARCHAR(15)   NOT NULL,              -- kg, litre, pcs
    stock_qty      DECIMAL(10,2) NOT NULL DEFAULT 0,
    reorder_level  DECIMAL(10,2) NOT NULL DEFAULT 5
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 5. PRODUCT_INGREDIENTS  (recipe: M:N between products and ingredients)
-- ---------------------------------------------------------------------
CREATE TABLE product_ingredients (
    product_id     INT           NOT NULL,
    ingredient_id  INT           NOT NULL,
    qty_required   DECIMAL(8,3)  NOT NULL,
    PRIMARY KEY (product_id, ingredient_id),
    FOREIGN KEY (product_id)    REFERENCES products(product_id)       ON DELETE CASCADE,
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 6. ORDERS
-- ---------------------------------------------------------------------
CREATE TABLE orders (
    order_id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id          INT           NOT NULL,
    order_date       TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    delivery_address VARCHAR(255)  NOT NULL,
    delivery_date    DATE,
    total_amount     DECIMAL(10,2) NOT NULL DEFAULT 0,
    status           ENUM('Pending','Confirmed','Baking','Out for Delivery',
                          'Delivered','Cancelled') NOT NULL DEFAULT 'Pending',
    notes            VARCHAR(255),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT,
    INDEX idx_orders_user (user_id),
    INDEX idx_orders_status (status)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 7. ORDER_ITEMS  (line items - unit_price is a snapshot at purchase time)
-- ---------------------------------------------------------------------
CREATE TABLE order_items (
    order_item_id  INT AUTO_INCREMENT PRIMARY KEY,
    order_id       INT           NOT NULL,
    product_id     INT           NOT NULL,
    quantity       INT           NOT NULL CHECK (quantity > 0),
    unit_price     DECIMAL(8,2)  NOT NULL,
    FOREIGN KEY (order_id)   REFERENCES orders(order_id)     ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE RESTRICT,
    INDEX idx_items_order (order_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 8. PAYMENTS  (one payment per order)
-- ---------------------------------------------------------------------
CREATE TABLE payments (
    payment_id     INT AUTO_INCREMENT PRIMARY KEY,
    order_id       INT           NOT NULL UNIQUE,
    method         ENUM('Cash on Delivery','UPI','Card') NOT NULL,
    amount         DECIMAL(10,2) NOT NULL,
    status         ENUM('Pending','Paid','Refunded') NOT NULL DEFAULT 'Pending',
    paid_at        TIMESTAMP     NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 9. REVIEWS
-- ---------------------------------------------------------------------
CREATE TABLE reviews (
    review_id      INT AUTO_INCREMENT PRIMARY KEY,
    product_id     INT           NOT NULL,
    user_id        INT           NOT NULL,
    rating         TINYINT       NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment        VARCHAR(500),
    created_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)    REFERENCES users(user_id)       ON DELETE CASCADE,
    UNIQUE KEY uq_review (product_id, user_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- VIEWS
-- ---------------------------------------------------------------------
-- Daily sales summary used by the admin dashboard
CREATE VIEW v_daily_sales AS
SELECT DATE(order_date)      AS sale_date,
       COUNT(*)              AS orders_count,
       SUM(total_amount)     AS revenue
FROM   orders
WHERE  status <> 'Cancelled'
GROUP  BY DATE(order_date);

-- Best-selling products
CREATE VIEW v_top_products AS
SELECT p.product_id, p.name,
       SUM(oi.quantity)                 AS units_sold,
       SUM(oi.quantity * oi.unit_price) AS revenue
FROM   order_items oi
JOIN   products p ON p.product_id = oi.product_id
JOIN   orders   o ON o.order_id   = oi.order_id
WHERE  o.status <> 'Cancelled'
GROUP  BY p.product_id, p.name
ORDER  BY units_sold DESC;
