# Online Bakery Management System
### Project Report — Flask · Python · MySQL

---

## 1. Abstract

The **Online Bakery Management System** is a web application that lets a bakery sell its products online and manage its daily operations from one place. Customers can browse cakes, breads, pastries and cookies, add items to a cart, choose a delivery date, pay, and track their order. The bakery owner (admin) gets a dashboard to manage products, categories, orders, ingredient stock and customers.

The system is built with **Python (Flask)** for the server logic, **MySQL** for persistent storage, and **HTML/CSS (Jinja2 templates)** for the user interface.

---

## 2. Problem Statement

Small and medium bakeries often depend on phone calls, WhatsApp messages and paper registers to take orders. This leads to:

- Missed or misunderstood orders (wrong flavour, date or message on a cake)
- No real-time view of what is in stock, so items are over-promised
- Raw ingredients running out without warning
- No sales history, so the owner cannot see best-sellers or daily revenue
- Customers cannot check their order status without calling

## 3. Objectives

1. Give customers a simple, attractive online storefront to browse and order bakery items.
2. Automate order capture, stock deduction and payment recording.
3. Give the admin tools to manage the catalogue, orders and inventory.
4. Warn the admin when finished products or raw ingredients run low.
5. Provide sales insight (revenue per day, best-selling products).
6. Store all data safely and consistently in a relational database.

## 4. Scope

**In scope**

| Area | Features |
|---|---|
| Customer | Register/login, browse, search, filter by category, product details, reviews, cart, checkout, order history, order tracking, cancel pending order |
| Admin | Dashboard, product CRUD, category management, order status workflow, ingredient inventory, customer list |
| System | Role-based access, password hashing, transactional order placement, stock control |

**Out of scope (future work):** real payment gateway, email/SMS notifications, image upload (URLs are used), multi-branch support.

## 5. Feasibility Study

| Type | Assessment |
|---|---|
| Technical | Flask and MySQL are free, well documented and run on any laptop. |
| Economic | Zero licence cost; hosting can start on a low-cost VPS or free tier. |
| Operational | The interface is simple enough for non-technical bakery staff. |

## 6. Technology Stack

| Layer | Technology | Why |
|---|---|---|
| Backend | Python 3.9+, Flask | Lightweight, easy to learn, ideal for academic and small business projects |
| Database | MySQL 8 (InnoDB) | Reliable, supports foreign keys and transactions |
| DB driver | mysql-connector-python | Official MySQL driver, supports connection pooling |
| Frontend | Jinja2 templates, HTML5, CSS3 | Server-rendered pages; no heavy JavaScript framework needed |
| Security | Werkzeug password hashing, parameterised SQL | Protects credentials and prevents SQL injection |

## 7. Requirements

### 7.1 Functional requirements

| ID | Requirement |
|---|---|
| FR1 | A visitor can register an account with name, email, phone, address and password. |
| FR2 | A user can log in and log out; the session identifies their role (customer/admin). |
| FR3 | Any visitor can view products, search by name/description, and filter by category. |
| FR4 | A user can add products to a cart, change quantities and remove items. |
| FR5 | A logged-in customer can check out by giving address, delivery date and payment method. |
| FR6 | Placing an order reduces product stock and records the order, its items and the payment. |
| FR7 | A customer can view their orders, follow the progress timeline and cancel a *Pending* order. |
| FR8 | A customer who received a product can rate and review it. |
| FR9 | The admin can add, edit, hide or delete products and manage categories. |
| FR10 | The admin can move an order through its status workflow; cancelling restores stock. |
| FR11 | The admin can manage ingredient stock and sees low-stock alerts. |
| FR12 | The admin dashboard shows totals, revenue by day, best-sellers and recent orders. |

### 7.2 Non-functional requirements

| Category | Requirement |
|---|---|
| Security | Passwords stored as salted hashes; admin pages restricted by role; SQL parameterised. |
| Data integrity | Foreign keys, CHECK constraints and transactions keep data consistent. |
| Usability | Responsive layout that works on phone, tablet and desktop. |
| Performance | Indexed foreign keys and connection pooling. |
| Maintainability | Separate config, database helper, application and templates. |

## 8. System Design

### 8.1 Architecture

```
 ┌────────────┐   HTTP    ┌──────────────────────────┐   SQL    ┌──────────┐
 │  Browser   │ ────────► │   Flask application      │ ───────► │  MySQL   │
 │ (customer/ │ ◄──────── │  routes + business logic │ ◄─────── │ bakery_db│
 │   admin)   │   HTML    │  Jinja2 templates + CSS  │  rows    └──────────┘
 └────────────┘           └──────────────────────────┘
                              │ config.py   │ db.py
```

The application follows a simple layered structure:

- **Presentation layer** — Jinja2 templates and CSS in `templates/` and `static/`
- **Application layer** — routes and business rules in `app.py`
- **Data layer** — `db.py` (connection pool and query helpers) and the MySQL schema

### 8.2 Modules

| Module | Responsibility |
|---|---|
| Authentication | Registration, login, logout, role checks (`login_required`, `admin_required`) |
| Catalogue | Product listing, search, category filter, product detail, reviews |
| Cart | Session-based cart with stock-aware quantity limits |
| Checkout & Orders | Transactional order creation, payment record, order tracking, cancellation |
| Admin – Products & Categories | CRUD for catalogue data |
| Admin – Orders | Status workflow, stock restoration on cancel, COD marked paid on delivery |
| Admin – Inventory | Ingredient stock, restock, low-stock alerts |
| Admin – Reports | Dashboard statistics from SQL views |

### 8.3 Order lifecycle

```
Pending ──► Confirmed ──► Baking ──► Out for Delivery ──► Delivered
   │            │           │                │
   └────────────┴───────────┴────────────────┴──► Cancelled   (admin; stock restored)

Customer may cancel only while the order is Pending.
```

### 8.4 Checkout flow (what happens when "Place Order" is clicked)

1. Validate address, payment method and delivery date (tomorrow or later).
2. Start a database **transaction**.
3. For each cart item: `SELECT … FOR UPDATE` to lock the product row and re-check stock.
4. Insert the `orders` row, then one `order_items` row per product (price snapshot).
5. Subtract the quantity from `products.stock_qty`.
6. Insert the `payments` row (UPI/Card = *Paid*, Cash on Delivery = *Pending*).
7. **Commit.** If anything fails, **rollback** — no partial orders are ever saved.
8. Clear the cart and show the order page.

### 8.5 Business rules

- Delivery charge is ₹40, **free** for subtotals of ₹500 or more (configurable in `config.py`).
- A product cannot be added beyond available stock.
- A product with past orders is hidden instead of deleted, preserving order history.
- A customer can review a product only after receiving it (one review per product per customer).
- A cancelled order cannot be changed again.

### 8.6 Page map

| Visitor / Customer | Admin |
|---|---|
| `/` Home | `/admin` Dashboard |
| `/products` Catalogue | `/admin/products`, `/new`, `/<id>/edit` |
| `/product/<id>` Detail | `/admin/categories` |
| `/cart` | `/admin/orders` |
| `/checkout` | `/admin/inventory` |
| `/orders`, `/orders/<id>` | `/admin/customers` |
| `/login`, `/register` | |

## 9. Security Measures

| Threat | Countermeasure |
|---|---|
| Password theft | Hashed with Werkzeug (`generate_password_hash`), never stored in plain text |
| SQL injection | All queries use `%s` parameter placeholders |
| Unauthorised admin access | `admin_required` decorator returns HTTP 403 for non-admins |
| Viewing others' orders | Order pages check that the order belongs to the logged-in user |
| Open redirect after login | `next` URL accepted only if it is a local path |
| Cross-site scripting | Jinja2 auto-escapes all output |
| Overselling | Row locking (`FOR UPDATE`) inside a transaction |

**Production hardening still recommended:** set a strong `SECRET_KEY`, run behind HTTPS, turn off `debug`, add CSRF tokens (e.g. Flask-WTF), and change the default admin password.

## 10. Testing

### 10.1 Test cases

| # | Scenario | Expected result |
|---|---|---|
| 1 | Register with an existing email | Error: account already exists |
| 2 | Login with wrong password | Error message, no session created |
| 3 | Visit `/admin` as a customer | HTTP 403 |
| 4 | Visit `/orders` while logged out | Redirect to login |
| 5 | Add more items than in stock | Quantity limited to stock, warning shown |
| 6 | Checkout with empty cart | Redirected to products |
| 7 | Checkout with a past delivery date | Error, order not created |
| 8 | Place a valid order | Order, items, payment saved; stock reduced |
| 9 | Customer cancels a Pending order | Status *Cancelled*, stock restored, paid amount marked *Refunded* |
| 10 | Admin sets status to *Delivered* on a COD order | Payment becomes *Paid* |
| 11 | Delete a product that has orders | Product hidden, not deleted |
| 12 | Review a product never received | Rejected |

### 10.2 Verification performed during development

All Python files compile, and every customer and admin route (36 requests, including login, cart, checkout, cancel, review and admin actions) was exercised with Flask's test client against a stubbed database layer, covering template rendering, access control and the checkout transaction sequence. The SQL scripts were checked statement by statement. **The final run against a real MySQL server must be done on your machine** by following the Implementation Guide.

## 11. Limitations

- Payment is simulated; no real gateway is connected.
- Product images are referenced by URL rather than uploaded.
- No email/SMS notifications.
- CSRF protection is not included in this academic version.

## 12. Future Enhancements

1. Integrate Razorpay / Stripe for real online payments.
2. Email and SMS order notifications.
3. Automatic ingredient deduction using the `product_ingredients` recipe table.
4. Image upload and storage.
5. Custom cake builder (size, flavour, message, photo cake).
6. Coupons, loyalty points and delivery slots.
7. Sales reports exported to PDF/Excel.
8. REST API and a mobile app.

## 13. Conclusion

The system digitises the complete bakery workflow — from a customer browsing a cake to the owner marking it delivered — while keeping stock and money records accurate through transactional database design. It is small enough to understand end-to-end yet complete enough to be used as a real starting point for a bakery business.
