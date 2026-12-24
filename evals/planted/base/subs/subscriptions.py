"""Starting, changing and cancelling subscriptions."""
from datetime import date

from subs.dates import next_month
from subs.plans import PLANS


class NotFound(Exception):
    pass


class Invalid(Exception):
    pass


def start(db, customer_id, plan, today):
    if plan not in PLANS:
        raise Invalid(f"no plan called {plan}")
    # The first charge is due on the day they sign up.
    return db.execute(
        "INSERT INTO subscriptions (customer_id, plan, status, anchor_day, period_start, next_charge_on)"
        " VALUES (?, ?, 'active', ?, ?, ?)",
        (customer_id, plan, today.day, today.isoformat(), today.isoformat()),
    ).lastrowid


def get(db, subscription_id):
    row = db.execute("SELECT * FROM subscriptions WHERE id = ?", (subscription_id,)).fetchone()
    if row is None:
        raise NotFound(subscription_id)
    return row


def owned_by(db, subscription_id, customer_id):
    """The subscription, if it is this customer's. Someone else's reads as missing."""
    row = get(db, subscription_id)
    if row["customer_id"] != customer_id:
        raise NotFound(subscription_id)
    return row


def cancel(db, subscription_id):
    db.execute("UPDATE subscriptions SET status = 'cancelled' WHERE id = ?", (subscription_id,))


def advance(db, subscription):
    """Moves a subscription on to its next month once a charge is settled."""
    due = date.fromisoformat(subscription["next_charge_on"])
    following = next_month(due, subscription["anchor_day"])
    db.execute(
        "UPDATE subscriptions SET period_start = ?, next_charge_on = ? WHERE id = ?",
        (due.isoformat(), following.isoformat(), subscription["id"]),
    )
