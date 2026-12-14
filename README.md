# 🥐 Online Bakery Management System

A full-stack web application for running an online bakery — built with **Flask**, **Python** and **MySQL**.

Customers browse products, order and track deliveries. The admin manages products, orders, ingredient stock and sees sales insight on a dashboard.

## Quick start

```bash
pip install -r requirements.txt
# edit config.py -> set DB_PASSWORD to your MySQL root password
python init_db.py        # creates bakery_db, tables, sample data, demo accounts
python app.py            # open http://127.0.0.1:5000
```

| Role | Login |
|---|---|
| Admin | `admin@bakery.com` / `admin123` |
| Customer | `customer@example.com` / `customer123` |

Requires Python 3.9+ and MySQL 8.0+.

## Documentation (read in this order)

| # | File | Use it for |
|---|---|---|
| 1 | [`docs/01_Project_Report.md`](docs/01_Project_Report.md) | Study: abstract, requirements, design, security, testing |
| 2 | [`docs/02_Database_Design.md`](docs/02_Database_Design.md) | Study: ER diagram, data dictionary, normalisation, queries |
| 3 | [`docs/03_Implementation_Guide.md`](docs/03_Implementation_Guide.md) | Implement: setup, walkthrough, code tour, troubleshooting |
| 4 | [`docs/04_Presentation_Outline.md`](docs/04_Presentation_Outline.md) | Present: slides, demo script, viva Q&A |

## Features

**Customer** — register/login · search & category filter · product details & reviews · session cart · checkout with delivery date and payment method · order tracking timeline · cancel pending orders

**Admin** — dashboard (revenue, best sellers, low-stock alerts) · product & category management · order status workflow · ingredient inventory · customer list

## Project structure

```
app.py  config.py  db.py  init_db.py  requirements.txt
database/   schema.sql  sample_data.sql
templates/  (customer pages)  admin/ (admin pages)
static/css/ style.css
docs/       4 documents
```

## Notes

- Payment is simulated (no real gateway). UPI/Card are recorded as paid.
- Change `SECRET_KEY`, the admin password and turn off `debug` before any real deployment (see the Implementation Guide, section 9).
