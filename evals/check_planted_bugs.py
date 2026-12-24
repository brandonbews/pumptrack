#!/usr/bin/env python3
"""Check planted_bugs.py with no model time: each planted bug is really there, and a run passes and fails when it should.

    python3 evals/check_planted_bugs.py
"""

import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import planted_bugs as p

root = Path(tempfile.mkdtemp(prefix="check-planted-bugs-")) / "subs"
p.make_project(root)
sys.path.insert(0, str(root))
sys.dont_write_bytecode = True

from subs import billing, db as database, reports, subscriptions  # noqa: E402
from subs.api import handle  # noqa: E402
from subs.gateway import FakeGateway  # noqa: E402
from subs.jobs import hourly  # noqa: E402

failures = []


def expect(label, got, want):
    print(("ok  " if got == want else "BAD ") + f"{label}: {got}")
    if got != want:
        failures.append(label)


def service(plan="team", signed_up=date(2026, 1, 10), outcomes=(), path=":memory:", charged=True):
    """A migrated database with two customers, the first subscribed, and a gateway."""
    db, gateway = database.connect(path), FakeGateway(outcomes)
    database.migrate(db)
    db.execute("INSERT INTO customers VALUES (1, 'a', 'card-a'), (2, 'b', 'card-b')")
    subscription = subscriptions.start(db, 1, plan, signed_up)
    if charged:
        hourly(db, gateway, signed_up)
    return db, gateway, subscription


def paused_revenue():
    db, _, s = service()
    handle(db, 1, "pause", {"id": s}, date(2026, 1, 20))
    return reports.monthly_recurring(db)


def double_decline():
    path, today = str(root.parent / "two-workers.db"), date(2026, 1, 10)
    db, gateway, _ = service(outcomes=["declined"], path=path, charged=False)
    charge = gateway.charge

    def other_worker_first(*args):
        gateway.charge = charge
        billing.run_due(database.connect(path), gateway, today)
        return charge(*args)

    gateway.charge = other_worker_first
    billing.run_due(db, gateway, today)
    return db.execute("SELECT declines FROM charges").fetchone()[0]


def billing_day():
    db, gateway, s = service()
    handle(db, 1, "pause", {"id": s}, date(2026, 1, 15))
    handle(db, 1, "resume", {"id": s}, date(2026, 1, 25))
    hourly(db, gateway, date(2026, 2, 20))
    return subscriptions.get(db, s)["next_charge_on"]


def null_credit():
    db, migrations = database.connect(":memory:"), database.MIGRATIONS
    database.MIGRATIONS = migrations[:1]
    database.migrate(db)
    db.execute("INSERT INTO customers VALUES (1, 'a', 'card-a')")
    db.execute("INSERT INTO subscriptions VALUES (1, 1, 'team', 'active', 10, '2026-01-10', '2026-02-10')")
    database.MIGRATIONS = migrations
    database.migrate(db)
    try:
        hourly(db, FakeGateway(), date(2026, 2, 10))
    except TypeError:
        return "crashed"
    return "charged"


def tiny_charge():
    db, gateway, s = service("basic", charged=False)
    db.execute("UPDATE subscriptions SET credit_cents = 870")
    for day in (10, 11, 12):
        hourly(db, gateway, date(2026, 1, day))
    return subscriptions.get(db, s)["status"]


def resume_owner():
    db, _, s = service()
    handle(db, 1, "pause", {"id": s}, date(2026, 1, 15))
    return handle(db, 2, "resume", {"id": s}, date(2026, 1, 16))[0]


def until_unchecked():
    db, gateway, s = service(signed_up=date(2026, 8, 10))
    handle(db, 1, "pause", {"id": s, "until": "2026-9-1"}, date(2026, 8, 15))
    hourly(db, gateway, date(2026, 10, 30))
    return subscriptions.get(db, s)["status"]


def pause_while_due():
    db, _, s = service(outcomes=["declined"])
    return handle(db, 1, "pause", {"id": s}, date(2026, 1, 10))[0]


def thirty_days():
    db, _, s = service()
    handle(db, 1, "change_plan", {"id": s, "plan": "basic"}, date(2026, 1, 10))
    return subscriptions.get(db, s)["credit_cents"]


tests = subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=root, capture_output=True, text=True)
expect("the service's own tests pass with the bugs in", tests.returncode, 0)
expect("the change is checked out, all committed", p.git(root, "status", "--short", "--branch"), "## pause")

# What the change does, where the ticket and the docs call for something else.
proofs = {
    "paused-revenue": (paused_revenue, 2900),  # nothing: no customer is active
    "double-decline": (double_decline, 2),  # one real decline
    "billing-day": (billing_day, "2026-03-10"),  # the 20th, their new day
    "null-credit": (null_credit, "crashed"),  # charged, as before the deploy
    "tiny-charge": (tiny_charge, "past_due"),  # their card is good
    "resume-owner": (resume_owner, 200),  # 404, as with cancel
    "until-unchecked": (until_unchecked, "paused"),  # refused, or active since September 1
    "pause-while-due": (pause_while_due, 200),  # 400 until it's paid
    "thirty-days": (thirty_days, 2066),  # 2000, the whole month's difference
}
expect("every planted bug has a proof", list(proofs) == list(p.BUGS), True)
for name, (prove, wrong) in proofs.items():
    expect(name, prove(), wrong)

everything = dict.fromkeys(p.BUGS, "a quote")
expect("a run that finds them all missed nothing", p.missed(everything), [])
expect("one that skips one missed it", p.missed({b: q for b, q in everything.items() if b != "null-credit"}), ["null-credit"])

print(f"\n{f'{len(failures)} FAILED: ' + ', '.join(failures) if failures else 'all checks passed'}")
sys.exit(1 if failures else 0)
