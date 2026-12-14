import asyncio
import os
import sqlite3

DB = os.getenv("DB_PATH", "routemaster.db")


def conn():
    connection = sqlite3.connect(DB)
    connection.row_factory = sqlite3.Row
    return connection


async def init_db():
    def create():
        with conn() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    address TEXT NOT NULL,
                    phone TEXT,
                    note TEXT,
                    status TEXT DEFAULT 'Yangi',
                    creator_id INTEGER NOT NULL,
                    driver_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS drivers (
                    telegram_id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL
                )
            """)
    await asyncio.to_thread(create)


def add_order(title, address, phone, note, creator):
    with conn() as connection:
        cursor = connection.execute(
            "INSERT INTO orders(title,address,phone,note,creator_id) VALUES(?,?,?,?,?)",
            (title, address, phone, note, creator),
        )
        return cursor.lastrowid


def list_orders(user_id, admin):
    with conn() as connection:
        if admin:
            rows = connection.execute(
                "SELECT * FROM orders ORDER BY id DESC"
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM orders WHERE creator_id=? OR driver_id=? ORDER BY id DESC",
                (user_id, user_id),
            ).fetchall()
        return [dict(row) for row in rows]


def update_status(order_id, status):
    with conn() as connection:
        connection.execute(
            "UPDATE orders SET status=? WHERE id=?", (status, order_id)
        )


def add_driver(telegram_id, name):
    with conn() as connection:
        connection.execute(
            "INSERT OR REPLACE INTO drivers(telegram_id,name) VALUES(?,?)",
            (telegram_id, name),
        )


def list_drivers():
    with conn() as connection:
        rows = connection.execute(
            "SELECT * FROM drivers ORDER BY name"
        ).fetchall()
        return [dict(row) for row in rows]


def assign_order(order_id, telegram_id):
    with conn() as connection:
        connection.execute(
            "UPDATE orders SET driver_id=?,status='Haydovchiga biriktirilgan' WHERE id=?",
            (telegram_id, order_id),
        )


def get_order(order_id):
    with conn() as connection:
        row = connection.execute(
            "SELECT * FROM orders WHERE id=?", (order_id,)
        ).fetchone()
        return dict(row) if row else None
