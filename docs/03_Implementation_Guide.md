# Implementation Guide
### Online Bakery Management System — Flask · Python · MySQL

Follow these steps in order. Total time: about 15 minutes.

---

## 1. Prerequisites

| Software | Version | Check with |
|---|---|---|
| Python | 3.9 or newer | `python --version` |
| MySQL Server | 8.0 or newer | `mysql --version` |
| pip | any recent | `pip --version` |
| Browser | Chrome / Edge / Firefox | |

> The product images in the sample data load from the internet, so you need an internet connection to see them. Without it, pages still work and show empty image boxes.

## 2. Project Structure

```
bakery_management/
├── app.py                  # Flask app: all routes and business logic
├── config.py               # Settings (DB credentials, delivery charge, admin login)
├── db.py                   # MySQL connection pool + query helpers
├── init_db.py              # One-command database setup
├── requirements.txt        # Python dependencies
├── database/
│   ├── schema.sql          # Creates bakery_db, 9 tables, 2 views
│   └── sample_data.sql     # Categories, 11 products, ingredients, recipes
├── templates/              # Jinja2 HTML pages
│   ├── base.html           # Layout: navbar, flash messages, footer
│   ├── home.html, products.html, product_detail.html, _product_card.html
│   ├── cart.html, checkout.html, orders.html, order_detail.html
│   ├── login.html, register.html, error.html
│   └── admin/              # dashboard, products, product_form, categories,
│                           # orders, inventory, customers, _bar
├── static/css/style.css    # All styling
└── docs/                   # This documentation
```

## 3. Step-by-Step Setup

### Step 1 — Open the project folder
```bash
cd bakery_management
```

### Step 2 — Create a virtual environment (recommended)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Make sure MySQL is running
- **Windows:** open *Services* and start `MySQL80`, or use MySQL Workbench.
- **macOS:** `brew services start mysql`
- **Linux:** `sudo systemctl start mysql`

Check you can log in: `mysql -u root -p`

### Step 5 — Set your MySQL password
Open `config.py` and change this line to your real MySQL root password:
```python
DB_PASSWORD = os.environ.get("DB_PASSWORD", "your_mysql_password")
```
Or set it without editing files:
```bash
# Windows (PowerShell)         $env:DB_PASSWORD="yourpassword"
# macOS / Linux                export DB_PASSWORD="yourpassword"
```

### Step 6 — Create the database
**Option A (recommended) — one command**
```bash
python init_db.py
```
This runs `schema.sql`, loads `sample_data.sql`, and creates the admin and demo customer accounts with properly hashed passwords.

**Option B — manual**
```bash
mysql -u root -p < database/schema.sql
mysql -u root -p bakery_db < database/sample_data.sql
```
Option B does not create any user accounts, so you must add an admin yourself (see *Troubleshooting → Create admin manually*). Do not run `init_db.py` afterwards, because it would drop and rebuild the database.

> ⚠️ `schema.sql` begins with `DROP DATABASE IF EXISTS bakery_db`. Running it again **erases all data** — that is intended for a clean start.

### Step 7 — Start the application
```bash
python app.py
```
Open **http://127.0.0.1:5000** in your browser.

## 4. Default Accounts

| Role | Email | Password |
|---|---|---|
| Admin | `admin@bakery.com` | `admin123` |
| Customer | `customer@example.com` | `customer123` |

Change the admin password before using the system for real (see section 9).

## 5. Walkthrough: Testing Every Feature

### Customer journey
1. **Home page** — hero banner, category tiles, newest products.
2. **Our Bakes** — try the category chips and the search box (e.g. "choco").
3. Click a product → see the description, stock and reviews.
4. **Add to cart** a few items (try more than the stock to see the warning).
5. Open **Cart** → change quantity, remove an item. Note delivery is free above ₹500.
6. **Proceed to Checkout** (log in as the demo customer when asked). Choose a delivery date and payment method → **Place Order**.
7. **My Orders** → open the order, see the progress timeline. Cancel it while *Pending* — stock returns.

### Admin journey
1. Log out, then log in as `admin@bakery.com`.
2. **Dashboard** — totals, revenue bars, best sellers, recent orders, low-stock alerts.
3. **Orders** → change a status: *Confirmed → Baking → Out for Delivery → Delivered*.
4. Log in again as the customer, open that order, and watch the timeline update. After *Delivered*, the product page shows the review form.
5. **Products** → add a new product, edit it, hide it.
6. **Categories** → add a category.
7. **Ingredients** → restock flour; ingredients below their reorder level are highlighted.
8. **Customers** → see orders count and total spent.

## 6. Code Walkthrough

### 6.1 `config.py`
Central place for settings. Every value can be overridden by an environment variable, so passwords need not be committed to source control.

### 6.2 `db.py`
Creates a **connection pool** (5 connections) and exposes three helpers:

| Function | Use |
|---|---|
| `query_all(sql, params)` | SELECT returning a list of dictionaries |
| `query_one(sql, params)` | SELECT returning one dictionary or `None` |
| `execute(sql, params)` | INSERT/UPDATE/DELETE, commits, returns last inserted id |

Always pass user input through `params` (the `%s` placeholders) — never by string concatenation.

### 6.3 `app.py` — main sections

| Section | Key routes / functions |
|---|---|
| Helpers | `login_required`, `admin_required` decorators; `cart_details()`; `delivery_charge()` |
| Auth | `/register`, `/login`, `/logout` — passwords via `generate_password_hash` / `check_password_hash` |
| Storefront | `/`, `/products` (search + category filter), `/product/<id>`, `/product/<id>/review` |
| Cart | `/cart`, `/cart/add/<id>`, `/cart/update/<id>`, `/cart/remove/<id>` — cart lives in the session as `{product_id: qty}` |
| Checkout | `/checkout` — the transactional order placement (see Database Design §9) |
| Orders | `/orders`, `/orders/<id>`, `/orders/<id>/cancel` |
| Admin | `/admin`, `/admin/products…`, `/admin/categories`, `/admin/orders`, `/admin/inventory`, `/admin/customers` |

### 6.4 Templates
`base.html` provides the navbar, flash messages and footer. Every other page uses `{% extends "base.html" %}` and fills `{% block content %}`. Admin pages also fill `{% block adminbar %}` with the admin navigation strip. `_product_card.html` is a reusable partial included by the home and products pages.

### 6.5 How a request flows (example: add to cart)
```
Browser POST /cart/add/3
   → cart_add() reads product 3 from MySQL
   → checks stock, updates session["cart"]
   → flash("Added to cart") and redirect back
   → base.html shows the flash message and updated cart count
```

## 7. Customisation

| Change | Where |
|---|---|
| Bakery name / colours | `templates/base.html` (brand text) and the `:root` colour variables at the top of `static/css/style.css` |
| Delivery charge and free-delivery limit | `DELIVERY_CHARGE`, `FREE_DELIVERY_ABOVE` in `config.py` |
| Currency symbol | Search the templates for `&#8377;` (₹) and replace |
| Add an order status | Edit the `ENUM` in `orders.status` in `schema.sql`, the `ORDER_STATUSES` list in `app.py`, and the timeline list in `order_detail.html` |
| Add a payment method | `payments.method` ENUM, the `<select>` in `checkout.html`, and the validation tuple in `checkout()` |

## 8. Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `ModuleNotFoundError: mysql` | Dependencies not installed | `pip install -r requirements.txt` |
| `Access denied for user 'root'` | Wrong password in `config.py` | Correct `DB_PASSWORD` |
| `Can't connect to MySQL server` | MySQL service not running | Start the MySQL service (Step 4) |
| `Unknown database 'bakery_db'` | Database not created | Run `python init_db.py` |
| `Duplicate entry … for key 'users.email'` | You loaded accounts into a database that already has them (e.g. ran Option B's manual insert twice) | Rerun `python init_db.py`, which rebuilds the database from scratch |
| `CHECK` constraint syntax error | MySQL older than 8.0.16 | Upgrade MySQL, or delete the `CHECK (...)` clauses |
| Images not showing | No internet | Use your own image URLs in admin → Products |
| Port 5000 already in use | Another app (e.g. AirPlay on macOS) | `flask --app app run --port 5001` |
| Port 3306 differs | Custom MySQL port | Set `DB_PORT` |

**Create admin manually** (if you used Option B in Step 6):
```bash
python -c "from werkzeug.security import generate_password_hash as g; print(g('admin123'))"
```
Copy the printed hash, then in MySQL:
```sql
USE bakery_db;
INSERT INTO users (full_name,email,password_hash,role)
VALUES ('Bakery Admin','admin@bakery.com','PASTE_HASH_HERE','admin');
```

## 9. Moving Towards Production

1. **Secret key** — set a long random `SECRET_KEY` environment variable.
2. **Debug off** — change `app.run(debug=True)` to `debug=False`, or run with a production server:
   ```bash
   pip install gunicorn
   gunicorn -w 3 -b 0.0.0.0:8000 app:app
   ```
3. **HTTPS** — place Nginx (or a hosting platform's TLS) in front of the app.
4. **Admin password** — change it by generating a new hash (see above) and updating the `users` row.
5. **MySQL user** — create a dedicated user instead of `root`:
   ```sql
   CREATE USER 'bakery'@'localhost' IDENTIFIED BY 'strong_password';
   GRANT SELECT, INSERT, UPDATE, DELETE ON bakery_db.* TO 'bakery'@'localhost';
   ```
   and set `DB_USER` / `DB_PASSWORD` accordingly.
6. **CSRF protection** — add Flask-WTF's `CSRFProtect`.
7. **Backups** — schedule `mysqldump` (see Database Design §10).

## 10. Verification Status

Before delivery, all Python files were compiled and all 36 customer/admin requests were run through Flask's test client against a stubbed database layer (templates render, role checks return 403/redirect correctly, and the checkout runs lock → insert order → insert items → reduce stock → insert payment → commit). The SQL files were checked statement by statement. A live run against a real MySQL server happens on your machine in Steps 6–7; if anything differs, the Troubleshooting table above covers the common causes.
