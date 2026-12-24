# How it runs

- `subs.jobs.hourly` runs every hour on two workers at once, so that one can be down. Both see the same database.
- `subs.db.migrate` runs at every deploy, against the live database, before the new code starts.
- `subs.reports.monthly_recurring` feeds the revenue figure the finance team reports. It is what active customers will pay in a month.
- `subs.api` is public. The signed-in customer's id comes from the session; everything else in a request is whatever the caller sent.
