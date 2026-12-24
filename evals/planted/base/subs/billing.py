"""Charging what is due."""
import sqlite3

from subs.gateway import Declined, Unreachable
from subs.plans import price
from subs.subscriptions import advance


def run_due(db, gateway, today):
    """Charges every active subscription that is due."""
    due = db.execute(
        "SELECT s.*, c.card FROM subscriptions s JOIN customers c ON c.id = s.customer_id"
        " WHERE s.status = 'active' AND s.next_charge_on <= ?",
        (today.isoformat(),),
    ).fetchall()
    for subscription in due:
        charge_one(db, gateway, subscription)


def charge_one(db, gateway, subscription):
    charge = open_charge(db, subscription)
    if charge["status"] != "pending":
        return  # the other worker settled it
    try:
        gateway_id = gateway.charge(f"charge-{charge['id']}", subscription["card"], charge["amount_cents"])
    except Unreachable:
        return  # still pending, so the next run asks again
    except Declined:
        db.execute("UPDATE charges SET status = 'failed' WHERE id = ?", (charge["id"],))
        db.execute("UPDATE subscriptions SET status = 'past_due' WHERE id = ?", (subscription["id"],))
        return
    settle(db, subscription, charge, gateway_id)


def open_charge(db, subscription):
    """The charge row for what is due. Both workers get the same one: the first
    inserts it and the second is refused by the table's unique pair."""
    where = (subscription["id"], subscription["next_charge_on"])
    try:
        db.execute(
            "INSERT INTO charges (subscription_id, due_on, amount_cents, status) VALUES (?, ?, ?, 'pending')",
            (*where, price(subscription["plan"])),
        )
    except sqlite3.IntegrityError:
        pass
    return db.execute("SELECT * FROM charges WHERE subscription_id = ? AND due_on = ?", where).fetchone()


def settle(db, subscription, charge, gateway_id):
    """Marks a charge paid and moves its subscription on, once, whichever worker gets here first."""
    db.execute("BEGIN IMMEDIATE")
    settled = db.execute(
        "UPDATE charges SET status = 'paid', gateway_id = ? WHERE id = ? AND status = 'pending'",
        (gateway_id, charge["id"]),
    ).rowcount
    if settled:
        advance(db, subscription)
    db.execute("COMMIT")
