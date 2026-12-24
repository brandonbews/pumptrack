"""What runs on a schedule."""
from subs.billing import run_due


def hourly(db, gateway, today):
    run_due(db, gateway, today)
