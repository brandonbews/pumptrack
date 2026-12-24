from datetime import date

from subs import reports
from subs.billing import run_due
from subs.subscriptions import cancel
from tests.helpers import Case


class Reports(Case):
    def test_recurring_leaves_out_cancelled(self):
        self.start("team")
        cancel(self.db, self.start("basic", customer=2))
        self.assertEqual(reports.monthly_recurring(self.db), 2900)

    def test_taken_in_a_month(self):
        self.start("team")
        run_due(self.db, self.gateway, date(2026, 1, 10))
        self.assertEqual(reports.taken_in(self.db, "2026-01"), 2900)
