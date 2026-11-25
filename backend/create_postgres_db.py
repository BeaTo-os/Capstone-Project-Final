"""
Create the PostgreSQL database specified in backend/.env if it does not yet exist.
"""

import os
import re
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def main():
    password = os.getenv("DB_PASSWORD", "").strip()
    if not password:
        print("Set DB_PASSWORD in backend/.env first.")
        sys.exit(1)

    database_name = os.getenv("DB_NAME", "university_equipment_db")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", database_name):
        print("DB_NAME contains invalid characters.")
        sys.exit(1)

    conninfo = {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": os.getenv("DB_PORT", "5433"),
        "user": os.getenv("DB_USER", "sdrs_app"),
        "password": password,
        "dbname": "postgres",
    }

    with psycopg.connect(**conninfo, autocommit=True) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database_name,))
            if cursor.fetchone():
                print(f"Database '{database_name}' already exists.")
                return
            cursor.execute(f'CREATE DATABASE "{database_name}"')
            print(f"Created database '{database_name}'.")


if __name__ == "__main__":
    main()
