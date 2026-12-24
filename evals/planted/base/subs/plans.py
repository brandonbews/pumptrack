"""What we sell, in cents a month."""

PLANS = {"basic": 900, "team": 2900, "business": 9900}


def price(plan):
    return PLANS[plan]
