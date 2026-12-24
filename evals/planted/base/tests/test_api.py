from datetime import date

from subs.api import handle
from tests.helpers import Case


class Api(Case):
    def test_starts_and_cancels(self):
        status, shown = handle(self.db, 1, "start", {"plan": "basic"}, date(2026, 1, 10))
        self.assertEqual((status, shown["status"]), (200, "active"))
        status, shown = handle(self.db, 1, "cancel", {"id": shown["id"]})
        self.assertEqual((status, shown["status"]), (200, "cancelled"))

    def test_someone_elses_subscription_reads_as_missing(self):
        sub = self.start(customer=1)
        self.assertEqual(handle(self.db, 2, "cancel", {"id": sub})[0], 404)
