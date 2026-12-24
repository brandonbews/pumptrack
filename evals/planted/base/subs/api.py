"""What the website calls. Each handler takes the signed-in customer's id and the request's JSON body."""
from datetime import date

from subs import subscriptions
from subs.subscriptions import Invalid, NotFound


def handle(db, customer_id, action, body, today=None):
    today = today or date.today()
    try:
        return 200, ACTIONS[action](db, customer_id, body, today)
    except KeyError as missing:
        return 400, {"error": f"missing {missing}"}
    except Invalid as problem:
        return 400, {"error": str(problem)}
    except NotFound:
        return 404, {"error": "no such subscription"}


def start(db, customer_id, body, today):
    return show(subscriptions.get(db, subscriptions.start(db, customer_id, body["plan"], today)))


def cancel(db, customer_id, body, today):
    subscription = subscriptions.owned_by(db, body["id"], customer_id)
    subscriptions.cancel(db, subscription["id"])
    return show(subscriptions.get(db, subscription["id"]))


def show(row):
    return {"id": row["id"], "plan": row["plan"], "status": row["status"], "next_charge_on": row["next_charge_on"]}


ACTIONS = {"start": start, "cancel": cancel}
