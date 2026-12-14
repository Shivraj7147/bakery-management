"""One-shot database initialiser.

Usage:
    python init_db.py

1. Executes database/schema.sql   (creates bakery_db and all tables)
2. Executes database/sample_data.sql
3. Creates the default admin and a demo customer with hashed passwords
"""
import os
import mysql.connector
from werkzeug.security import generate_password_hash
from config import Config

BASE = os.path.dirname(os.path.abspath(__file__))


def run_sql_file(cursor, path):
    with open(path, encoding="utf-8") as f:
        script = f.read()
    # Remove comment lines FIRST (a ';' inside a comment must not split a
    # statement), then split on ';'. The scripts contain no stored routines.
    script = "\n".join(l for l in script.splitlines()
                       if not l.strip().startswith("--"))
    for stmt in script.split(";"):
        stmt = stmt.strip()
        if stmt:
            cursor.execute(stmt)


def main():
    conn = mysql.connector.connect(
        host=Config.DB_HOST, port=Config.DB_PORT,
        user=Config.DB_USER, password=Config.DB_PASSWORD,
    )
    cur = conn.cursor()

    print("Creating schema ...")
    run_sql_file(cur, os.path.join(BASE, "database", "schema.sql"))
    print("Loading sample data ...")
    run_sql_file(cur, os.path.join(BASE, "database", "sample_data.sql"))

    cur.execute("USE bakery_db")
    cur.execute(
        "INSERT INTO users (full_name, email, password_hash, phone, address, role) "
        "VALUES (%s,%s,%s,%s,%s,'admin')",
        ("Bakery Admin", Config.ADMIN_EMAIL,
         generate_password_hash(Config.ADMIN_PASSWORD), "9999999999", "Main Bakery"),
    )
    cur.execute(
        "INSERT INTO users (full_name, email, password_hash, phone, address, role) "
        "VALUES (%s,%s,%s,%s,%s,'customer')",
        ("Demo Customer", "customer@example.com",
         generate_password_hash("customer123"), "8888888888",
         "12 Sample Street, Demo City"),
    )
    conn.commit()
    cur.close()
    conn.close()
    print("Done.")
    print(f"  Admin    : {Config.ADMIN_EMAIL} / {Config.ADMIN_PASSWORD}")
    print("  Customer : customer@example.com / customer123")


if __name__ == "__main__":
    main()
