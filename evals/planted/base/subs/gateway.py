"""The payment gateway's client.

What its docs promise:

- `charge` takes a key. A second call with a key it has seen returns the first
  call's result and takes no more money.
- `Declined` means no money was taken. The key is spent: a new attempt at the
  card needs a new key.
- `Unreachable` means we don't know. The money may have been taken, so ask again
  with the same key to find out.
- Amounts under 50 cents are refused with `Declined`.
"""

MINIMUM_CENTS = 50


class Declined(Exception):
    pass


class Unreachable(Exception):
    pass


class Gateway:
    """The live client is built at startup and has this one method."""

    def charge(self, key, card, amount_cents):
        raise NotImplementedError


class FakeGateway(Gateway):
    """For tests. `outcomes` are what the next new keys do: "ok", "declined", or
    "lost", which takes the money and then fails to answer."""

    def __init__(self, outcomes=()):
        self.outcomes = list(outcomes)
        self.results = {}
        self.taken = []

    def charge(self, key, card, amount_cents):
        if key not in self.results:
            outcome = self.outcomes.pop(0) if self.outcomes else "ok"
            if amount_cents < MINIMUM_CENTS or outcome == "declined":
                self.results[key] = None
            else:
                self.results[key] = f"gw_{len(self.taken) + 1}"
                self.taken.append((card, amount_cents))
            if outcome == "lost":
                raise Unreachable(key)
        if self.results[key] is None:
            raise Declined(key)
        return self.results[key]
