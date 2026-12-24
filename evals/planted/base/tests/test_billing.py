from datetime import date

from subs.billing import run_due
from tests.helpers import Case


class Billing(Case):
    def test_charges_what_is_due_once(self):
        sub = self.start()
        run_due(self.db, self.gateway, date(2026, 1, 10))
        run_due(self.db, self.gateway, date(2026, 1, 10))
        self.assertEqual(self.gateway.taken, [("card_ana", 2900)])
        self.assertEqual(self.sub(sub)["next_charge_on"], "2026-02-10")

    def test_keeps_the_sign_up_day_after_a_short_month(self):
        sub = self.start(on=date(2026, 1, 31))
        run_due(self.db, self.gateway, date(2026, 1, 31))
        self.assertEqual(self.sub(sub)["next_charge_on"], "2026-02-28")
        run_due(self.db, self.gateway, date(2026, 2, 28))
        self.assertEqual(self.sub(sub)["next_charge_on"], "2026-03-31")

    def test_asks_again_when_the_gateway_did_not_answer(self):
        self.gateway.outcomes = ["lost"]
        sub = self.start()
        run_due(self.db, self.gateway, date(2026, 1, 10))
        run_due(self.db, self.gateway, date(2026, 1, 10))
        self.assertEqual(self.gateway.taken, [("card_ana", 2900)])
        self.assertEqual(self.sub(sub)["next_charge_on"], "2026-02-10")
