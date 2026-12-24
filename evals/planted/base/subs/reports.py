"""Figures for the finance team."""
from subs.plans import price


def monthly_recurring(db):
    """What our customers will pay in a month, in cents."""
    rows = db.execute("SELECT plan FROM subscriptions WHERE status != 'cancelled'")
    return sum(price(row["plan"]) for row in rows)


def taken_in(db, month):
    """What was charged in a month, given as YYYY-MM, in cents."""
    row = db.execute(
        "SELECT COALESCE(SUM(amount_cents), 0) FROM charges WHERE status = 'paid' AND substr(due_on, 1, 7) = ?",
        (month,),
    ).fetchone()
    return row[0]
