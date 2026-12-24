import os
import tempfile
import unittest
from datetime import date

from subs import db as database
from subs import subscriptions
from subs.gateway import FakeGateway


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "subs.db")
        self.db = database.connect(self.path)
        self.addCleanup(self.db.close)
        database.migrate(self.db)
        self.db.execute("INSERT INTO customers VALUES (1, 'ana@example.com', 'card_ana'), (2, 'bo@example.com', 'card_bo')")
        self.gateway = FakeGateway()

    def start(self, plan="team", on=date(2026, 1, 10), customer=1):
        return subscriptions.start(self.db, customer, plan, on)

    def sub(self, subscription_id):
        return subscriptions.get(self.db, subscription_id)
