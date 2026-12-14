# Database Design Document
### Online Bakery Management System — MySQL 8 (`bakery_db`)

---

## 1. Overview

| Item | Value |
|---|---|
| Database name | `bakery_db` |
| Engine | InnoDB (foreign keys + transactions) |
| Character set | `utf8mb4` / `utf8mb4_unicode_ci` |
| Tables | 9 |
| Views | 2 |
| Script | `database/schema.sql` (structure), `database/sample_data.sql` (demo data) |

## 2. Entities and Relationships

| Entity | Purpose |
|---|---|
| `users` | Customers and admins (separated by `role`) |
| `categories` | Groups of products (Cakes, Breads, …) |
| `products` | Items for sale |
| `ingredients` | Raw material stock |
| `product_ingredients` | Recipe linking products to ingredients (many-to-many) |
| `orders` | One row per customer order |
| `order_items` | Products inside an order (many-to-many between orders and products) |
| `payments` | Payment for an order (one-to-one) |
| `reviews` | Customer ratings of products |

### Relationship summary

| Relationship | Cardinality | Foreign key |
|---|---|---|
| category → products | 1 : N | `products.category_id` |
| user → orders | 1 : N | `orders.user_id` |
| order → order_items | 1 : N | `order_items.order_id` |
| product → order_items | 1 : N | `order_items.product_id` |
| order → payment | 1 : 1 | `payments.order_id` (UNIQUE) |
| product ↔ ingredient | M : N | `product_ingredients` (composite PK) |
| user → reviews | 1 : N | `reviews.user_id` |
| product → reviews | 1 : N | `reviews.product_id` |

## 3. ER Diagram

Renders automatically in GitHub, VS Code (Markdown Preview Mermaid Support) and most Markdown viewers. A plain-text version follows for tools that do not support Mermaid.

```mermaid
erDiagram
    USERS ||--o{ ORDERS : places
    USERS ||--o{ REVIEWS : writes
    CATEGORIES ||--o{ PRODUCTS : groups
    PRODUCTS ||--o{ ORDER_ITEMS : "sold as"
    PRODUCTS ||--o{ REVIEWS : receives
    PRODUCTS ||--o{ PRODUCT_INGREDIENTS : "made from"
    INGREDIENTS ||--o{ PRODUCT_INGREDIENTS : "used in"
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--|| PAYMENTS : "paid by"

    USERS {
        int user_id PK
        varchar full_name
        varchar email UK
        varchar password_hash
        varchar phone
        varchar address
        enum role
        timestamp created_at
    }
    CATEGORIES {
        int category_id PK
        varchar name UK
        varchar description
    }
    PRODUCTS {
        int product_id PK
        int category_id FK
        varchar name
        text description
        decimal price
        int stock_qty
        varchar image_url
        tinyint is_available
        timestamp created_at
    }
    INGREDIENTS {
        int ingredient_id PK
        varchar name UK
        varchar unit
        decimal stock_qty
        decimal reorder_level
    }
    PRODUCT_INGREDIENTS {
        int product_id PK,FK
        int ingredient_id PK,FK
        decimal qty_required
    }
    ORDERS {
        int order_id PK
        int user_id FK
        timestamp order_date
        varchar delivery_address
        date delivery_date
        decimal total_amount
        enum status
        varchar notes
    }
    ORDER_ITEMS {
        int order_item_id PK
        int order_id FK
        int product_id FK
        int quantity
        decimal unit_price
    }
    PAYMENTS {
        int payment_id PK
        int order_id FK,UK
        enum method
        decimal amount
        enum status
        timestamp paid_at
    }
    REVIEWS {
        int review_id PK
        int product_id FK
        int user_id FK
        tinyint rating
        varchar comment
        timestamp created_at
    }
```

### Plain-text version

```
 CATEGORIES 1───N PRODUCTS 1───N ORDER_ITEMS N───1 ORDERS N───1 USERS
                     │  │                            │            │
                     │  └──N REVIEWS N───────────────┼────────────┘ (user writes)
                     │                               1
               PRODUCT_INGREDIENTS                PAYMENTS
                     │
                 INGREDIENTS
```

## 4. Data Dictionary

### 4.1 `users`
| Column | Type | Constraints | Description |
|---|---|---|---|
| user_id | INT | PK, AUTO_INCREMENT | Unique user id |
| full_name | VARCHAR(100) | NOT NULL | Name |
| email | VARCHAR(120) | NOT NULL, UNIQUE | Login id |
| password_hash | VARCHAR(255) | NOT NULL | Salted hash (never plain text) |
| phone | VARCHAR(20) | | Contact number |
| address | VARCHAR(255) | | Default delivery address |
| role | ENUM('customer','admin') | NOT NULL, default 'customer' | Access level |
| created_at | TIMESTAMP | default CURRENT_TIMESTAMP | Registration time |

### 4.2 `categories`
| Column | Type | Constraints | Description |
|---|---|---|---|
| category_id | INT | PK, AUTO_INCREMENT | |
| name | VARCHAR(60) | NOT NULL, UNIQUE | Category name |
| description | VARCHAR(255) | | Short text |

### 4.3 `products`
| Column | Type | Constraints | Description |
|---|---|---|---|
| product_id | INT | PK, AUTO_INCREMENT | |
| category_id | INT | FK → categories, NOT NULL, ON DELETE RESTRICT | |
| name | VARCHAR(100) | NOT NULL | |
| description | TEXT | | |
| price | DECIMAL(8,2) | NOT NULL, CHECK ≥ 0 | Selling price (₹) |
| stock_qty | INT | NOT NULL, default 0, CHECK ≥ 0 | Ready-to-sell units |
| image_url | VARCHAR(255) | | Picture link |
| is_available | TINYINT(1) | default 1 | 0 = hidden from shop |
| created_at | TIMESTAMP | | |

Indexes: `idx_products_category`, `idx_products_available`.

### 4.4 `ingredients`
| Column | Type | Constraints | Description |
|---|---|---|---|
| ingredient_id | INT | PK | |
| name | VARCHAR(80) | NOT NULL, UNIQUE | e.g. Wheat Flour |
| unit | VARCHAR(15) | NOT NULL | kg / litre / pcs |
| stock_qty | DECIMAL(10,2) | default 0 | Current stock |
| reorder_level | DECIMAL(10,2) | default 5 | Alert threshold |

### 4.5 `product_ingredients`
| Column | Type | Constraints | Description |
|---|---|---|---|
| product_id | INT | PK, FK → products, ON DELETE CASCADE | |
| ingredient_id | INT | PK, FK → ingredients, ON DELETE CASCADE | |
| qty_required | DECIMAL(8,3) | NOT NULL | Amount of ingredient per unit of product |

### 4.6 `orders`
| Column | Type | Constraints | Description |
|---|---|---|---|
| order_id | INT | PK | |
| user_id | INT | FK → users, NOT NULL | Who ordered |
| order_date | TIMESTAMP | default CURRENT_TIMESTAMP | |
| delivery_address | VARCHAR(255) | NOT NULL | Address at order time |
| delivery_date | DATE | | Requested delivery day |
| total_amount | DECIMAL(10,2) | NOT NULL | Items + delivery charge |
| status | ENUM('Pending','Confirmed','Baking','Out for Delivery','Delivered','Cancelled') | default 'Pending' | Workflow state |
| notes | VARCHAR(255) | | Special instructions |

Indexes: `idx_orders_user`, `idx_orders_status`.

### 4.7 `order_items`
| Column | Type | Constraints | Description |
|---|---|---|---|
| order_item_id | INT | PK | |
| order_id | INT | FK → orders, ON DELETE CASCADE | |
| product_id | INT | FK → products, ON DELETE RESTRICT | |
| quantity | INT | NOT NULL, CHECK > 0 | |
| unit_price | DECIMAL(8,2) | NOT NULL | **Price snapshot** at purchase time |

### 4.8 `payments`
| Column | Type | Constraints | Description |
|---|---|---|---|
| payment_id | INT | PK | |
| order_id | INT | FK → orders, **UNIQUE** | One payment per order |
| method | ENUM('Cash on Delivery','UPI','Card') | NOT NULL | |
| amount | DECIMAL(10,2) | NOT NULL | |
| status | ENUM('Pending','Paid','Refunded') | default 'Pending' | |
| paid_at | TIMESTAMP | NULL | |

### 4.9 `reviews`
| Column | Type | Constraints | Description |
|---|---|---|---|
| review_id | INT | PK | |
| product_id | INT | FK → products, ON DELETE CASCADE | |
| user_id | INT | FK → users, ON DELETE CASCADE | |
| rating | TINYINT | NOT NULL, CHECK 1–5 | |
| comment | VARCHAR(500) | | |
| created_at | TIMESTAMP | | |

Unique key `uq_review (product_id, user_id)` — one review per customer per product.

## 5. Views

| View | Purpose | Used by |
|---|---|---|
| `v_daily_sales` | Orders count and revenue per day (cancelled excluded) | Dashboard revenue bars |
| `v_top_products` | Units sold and revenue per product, best first | Dashboard "Best sellers" |

## 6. Normalisation

| Form | How the design satisfies it |
|---|---|
| **1NF** | Every column holds a single atomic value; no repeating groups (order lines are in `order_items`, not packed into `orders`). |
| **2NF** | In tables with composite keys (`product_ingredients`), `qty_required` depends on the *whole* key (product + ingredient). |
| **3NF** | No transitive dependencies: category name lives only in `categories`; customer details only in `users`. |

**Deliberate, documented denormalisation**

- `order_items.unit_price` copies the product price at purchase time so that later price changes never alter past invoices.
- `orders.total_amount` stores the final billed value (items + delivery charge) as a historical record.
- `orders.delivery_address` stores the address used for that order, since the customer's profile address may change later.

## 7. Integrity Rules

| Rule | Mechanism |
|---|---|
| No product without a valid category | FK `products.category_id` |
| A category with products cannot be deleted | `ON DELETE RESTRICT` |
| A product with order history cannot be deleted | `order_items.product_id … RESTRICT` (the app hides it instead) |
| Deleting an order removes its lines and payment | `ON DELETE CASCADE` |
| Negative price/stock impossible | `CHECK` constraints |
| Rating limited to 1–5 | `CHECK` constraint |
| Unique email, category name, ingredient name | `UNIQUE` constraints |
| Order placement is all-or-nothing | InnoDB transaction + `FOR UPDATE` row locks |

## 8. Useful Queries (for demonstration / viva)

```sql
-- 1. Best-selling products
SELECT * FROM v_top_products LIMIT 5;

-- 2. Revenue per day
SELECT * FROM v_daily_sales ORDER BY sale_date DESC;

-- 3. Full order invoice
SELECT o.order_id, u.full_name, p.name, oi.quantity, oi.unit_price,
       oi.quantity * oi.unit_price AS line_total
FROM orders o
JOIN users u        ON u.user_id    = o.user_id
JOIN order_items oi ON oi.order_id  = o.order_id
JOIN products p     ON p.product_id = oi.product_id
WHERE o.order_id = 1;

-- 4. Products running low
SELECT name, stock_qty FROM products WHERE stock_qty <= 5 ORDER BY stock_qty;

-- 5. Ingredients that must be re-ordered
SELECT name, stock_qty, unit, reorder_level
FROM ingredients WHERE stock_qty <= reorder_level;

-- 6. Average rating per product
SELECT p.name, ROUND(AVG(r.rating),1) AS avg_rating, COUNT(*) AS reviews
FROM reviews r JOIN products p ON p.product_id = r.product_id
GROUP BY p.product_id, p.name ORDER BY avg_rating DESC;

-- 7. Top customers by spend
SELECT u.full_name, COUNT(o.order_id) AS orders, SUM(o.total_amount) AS spent
FROM users u JOIN orders o ON o.user_id = u.user_id
WHERE o.status <> 'Cancelled'
GROUP BY u.user_id, u.full_name ORDER BY spent DESC;

-- 8. Raw ingredients needed for a product (recipe)
SELECT i.name, pi.qty_required, i.unit
FROM product_ingredients pi JOIN ingredients i ON i.ingredient_id = pi.ingredient_id
WHERE pi.product_id = 1;
```

## 9. Transaction used for checkout

```sql
START TRANSACTION;
  SELECT stock_qty FROM products WHERE product_id = ? FOR UPDATE;   -- lock + re-check
  INSERT INTO orders (...)       VALUES (...);
  INSERT INTO order_items (...)  VALUES (...);                      -- per product
  UPDATE products SET stock_qty = stock_qty - ? WHERE product_id = ?;
  INSERT INTO payments (...)     VALUES (...);
COMMIT;      -- any error in between => ROLLBACK
```

Two customers buying the last cake at the same moment cannot both succeed: the second one waits for the lock, then sees the reduced stock and is rejected.

## 10. Backup and Maintenance

```bash
# Backup
mysqldump -u root -p bakery_db > bakery_backup.sql
# Restore
mysql -u root -p bakery_db < bakery_backup.sql
```
