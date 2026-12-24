"""Billing dates."""
import calendar
from datetime import date


def day_in_month(year, month, day):
    """The given day of a month, or the month's last day when it is shorter."""
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def next_month(on, anchor_day):
    """The charge date a month after `on`. A customer who signed up on the 31st
    is charged on the 28th in February and on the 31st again in March."""
    year, month = (on.year + 1, 1) if on.month == 12 else (on.year, on.month + 1)
    return day_in_month(year, month, anchor_day)
