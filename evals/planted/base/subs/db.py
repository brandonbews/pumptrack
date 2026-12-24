"""The database: its schema, as migrations that each run once."""
import sqlite3

MIGRATIONS = [
    """
    CREATE TABLE customers (id INTEGER PRIMARY KEY, email TEXT NOT NULL, card TEXT NOT NULL);
    CREATE TABLE subscriptions (
        id INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL REFERENCES customers(id),
        plan TEXT NOT NULL,
        status TEXT NOT NULL,          -- active, past_due or cancelled
        anchor_day INTEGER NOT NULL,   -- the day of the month the customer signed up on
        period_start TEXT NOT NULL,
        next_charge_on TEXT NOT NULL
    );
    CREATE TABLE charges (
        id INTEGER PRIMARY KEY,
        subscription_id INTEGER NOT NULL REFERENCES subscriptions(id),
        due_on TEXT NOT NULL,
        amount_cents INTEGER NOT NULL,
        status TEXT NOT NULL,          -- pending, paid or failed
        gateway_id TEXT,
        UNIQUE (subscription_id, due_on)
    );
    """,
]


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def migrate(db):
    done = db.execute("PRAGMA user_version").fetchone()[0]
    for number, script in enumerate(MIGRATIONS[done:], start=done + 1):
        db.executescript(f"BEGIN; {script} PRAGMA user_version = {number}; COMMIT;")
