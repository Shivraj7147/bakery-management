# Presentation Outline & Viva Preparation
### Online Bakery Management System

Suggested length: **15–18 minutes** (12 slides + live demo). Copy each slide's bullets into PowerPoint / Google Slides; speaker notes are in *italics*.

---

## Slide 1 — Title
**Online Bakery Management System**
Flask · Python · MySQL
Presented by: *[Your name]* | Guide: *[Guide name]* | *[College / Date]*

*Greet the panel and state the project name in one sentence.*

## Slide 2 — Problem Statement
- Bakeries still take orders by phone and WhatsApp
- Wrong or forgotten orders, especially custom cake details
- No live view of product or ingredient stock
- No sales history or reports
- Customers cannot track their order

*Give one relatable example: a customer orders a birthday cake by call and the date is forgotten.*

## Slide 3 — Objectives
1. Online storefront for customers
2. Automated order, stock and payment handling
3. Admin tools for catalogue, orders and inventory
4. Low-stock alerts and sales insight
5. Secure, consistent data storage

## Slide 4 — Technology Stack
| Layer | Technology |
|---|---|
| Backend | Python + Flask |
| Database | MySQL 8 (InnoDB) |
| Frontend | HTML5, CSS3, Jinja2 |
| Security | Werkzeug password hashing, parameterised SQL |

*Explain why Flask: lightweight, quick to build, easy to understand end to end.*

## Slide 5 — System Architecture
Use the diagram from the Project Report §8.1:
Browser → Flask (routes + business logic + templates) → MySQL

*Point out the three layers: presentation, application, data.*

## Slide 6 — Features
| Customer | Admin |
|---|---|
| Register / login | Dashboard & reports |
| Search & filter products | Product and category management |
| Cart & checkout | Order status workflow |
| Order tracking & cancellation | Ingredient inventory & alerts |
| Reviews | Customer list |

## Slide 7 — Database Design (ER Diagram)
Paste the ER diagram from the Database Design document (render the Mermaid block, or screenshot it).
- 9 tables, 2 views
- Key relationships: category→products, user→orders, order→items, order→payment, product↔ingredient

*Walk through one order: user → order → items → product, plus one payment.*

## Slide 8 — Database Highlights
- Third Normal Form
- Foreign keys with RESTRICT / CASCADE rules
- CHECK constraints (price ≥ 0, rating 1–5)
- `unit_price` snapshot keeps old invoices correct
- Views feed the dashboard (`v_daily_sales`, `v_top_products`)

## Slide 9 — Order Lifecycle & Checkout Transaction
```
Pending → Confirmed → Baking → Out for Delivery → Delivered
                                        (Cancelled — stock restored)
```
Checkout = one **transaction**: lock stock → create order → add items → reduce stock → record payment → commit (rollback on any error).

*Stress that no half-finished orders can ever exist.*

## Slide 10 — Security
- Password hashing (never plain text)
- Parameterised SQL → no SQL injection
- Role-based access (admin pages return 403 for customers)
- Customers can only open their own orders
- Row locking prevents overselling

## Slide 11 — Testing
Show 4–5 rows from the test-case table (Project Report §10.1): wrong login, admin URL as customer, over-stock quantity, past delivery date, cancel order restores stock.

## Slide 12 — Limitations & Future Scope
- Simulated payment → integrate Razorpay / Stripe
- Email / SMS notifications
- Image upload, custom cake builder
- Automatic ingredient deduction from recipes
- Coupons, loyalty points, mobile app

## Slide 13 — Conclusion & Thank You
The system digitises the whole bakery workflow with accurate stock and money records. *Questions?*

---

## Live Demo Script (5 minutes)

| Min | Action | Say |
|---|---|---|
| 0:00 | Open home page | "Customers see fresh products and categories." |
| 0:30 | Search "choco", filter by Cakes | "Search and category filter run as SQL queries." |
| 1:00 | Add 2–3 items to cart, open cart | "Cart is session-based; quantity is limited by stock; free delivery above ₹500." |
| 1:45 | Log in as customer → Checkout → Place order | "This runs as a single database transaction." |
| 2:30 | My Orders → open order | "Customer sees the progress timeline." |
| 3:00 | Log in as admin → Dashboard | "Revenue, best sellers, low-stock alerts." |
| 3:40 | Orders → set status to Delivered | "COD payment becomes Paid automatically." |
| 4:15 | Products → edit stock/price | "Admin controls the catalogue." |
| 4:45 | Ingredients → show low stock | "Raw material alerts." |

**Demo accounts:** admin `admin@bakery.com / admin123` — customer `customer@example.com / customer123`

---

## Viva Questions and Model Answers

**1. Why did you choose Flask instead of Django?**
Flask is lightweight and gives full control, which makes the flow of the application easy to explain. Django has more built-in features (admin, ORM) but would hide some of what this project aims to demonstrate.

**2. How do you prevent SQL injection?**
Every query passes user input as parameters (`%s` placeholders) to `mysql-connector`, so input is never concatenated into SQL text.

**3. How are passwords stored?**
As salted hashes using Werkzeug's `generate_password_hash`; login compares with `check_password_hash`. The original password cannot be recovered.

**4. What is a transaction and where did you use it?**
A transaction groups several SQL statements into one all-or-nothing unit. Checkout uses it: order, items, stock update and payment are committed together or rolled back together.

**5. How do you stop two customers buying the last item?**
`SELECT … FOR UPDATE` locks the product row inside the transaction. The second customer waits, then sees the lowered stock and gets an error.

**6. Why does `order_items` store `unit_price`?**
Product prices change over time. Copying the price at purchase time keeps past orders and revenue figures correct. It is a deliberate, documented denormalisation.

**7. Which normal form is the database in?**
Third normal form. Repeating groups are split into `order_items`; there are no partial or transitive dependencies.

**8. Why can't a product with orders be deleted?**
`order_items.product_id` uses `ON DELETE RESTRICT` to protect history. The app hides such a product (`is_available = 0`) instead.

**9. What is the difference between `ON DELETE CASCADE` and `RESTRICT`?**
CASCADE deletes dependent rows automatically (deleting an order removes its items). RESTRICT blocks the delete while dependent rows exist.

**10. How is admin access protected?**
The `admin_required` decorator checks `session["role"]` and returns HTTP 403 otherwise; admin routes also require login.

**11. How does the cart work?**
It is stored in Flask's signed session cookie as `{product_id: quantity}`. It is checked against live stock and prices when displayed and at checkout.

**12. What are views and why did you use them?**
A view is a saved SELECT. `v_daily_sales` and `v_top_products` keep the dashboard queries simple and reusable.

**13. What is a connection pool?**
A set of ready MySQL connections reused across requests, which is faster than opening a new connection each time.

**14. What would you add next?**
A real payment gateway, notifications, automatic ingredient deduction from recipes, and CSRF protection.

**15. What are the limitations?**
Simulated payments, image URLs instead of uploads, and no CSRF tokens in this academic version.
