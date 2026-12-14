"""Application configuration.

Values can be overridden with environment variables so that credentials are
never hard-coded in a real deployment.
"""
import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-in-production")

    # MySQL connection settings
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = int(os.environ.get("DB_PORT", 3306))
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "your_mysql_password")
    DB_NAME = os.environ.get("DB_NAME", "bakery_db")

    # Default admin account created by init_db.py
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@bakery.com")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

    DELIVERY_CHARGE = 40.00          # flat delivery fee (INR)
    FREE_DELIVERY_ABOVE = 500.00     # free delivery threshold
