---
name: review
description: Review a code change for bugs, gaps against its goal and broken principles, and report only the findings that matter. Use when asked to review a diff, a branch or commits.
---

# Review

**Your goal:** say whether a change does what it set out to do, and report only the findings worth acting on.

Work from the change and its goal, such as a ticket or a PR description. If you can't find a goal, say so. Change nothing and post nothing.

## What to look for

- **Bugs:** hunt for them following `find-bugs`.
- **The goal:** everything it asks for is done, and nothing beyond it was added. Fixing the same mistake everywhere it appears counts as part of the work.
- **The principles:** hold it to `principles`, and flag changed behavior that no test would catch breaking.

Drop matters of taste.

## Report

The verdict first: ready, or not and why. Then the findings, as **must fix** (blocks landing), **should fix** (will cost later) and **optional**. For each: `path:line`, the problem, why it matters, and the fix, with the proof for a bug. Bugs you couldn't settle go last, on their own.
