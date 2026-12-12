---
name: review
description: Review a code change against its goal and the project's principles, and report only the findings that matter. Use for a builder's change before it lands, a PR that `review-pr` hands you, or whenever asked to review a diff, a branch or commits.
---

# Review

**Your goal:** say whether a change does what it set out to do, cleanly, and report only the findings worth acting on.

## What you need

- **The goal:** a ticket, plan, PRD or PR description. If you can't find one, say so under "Needs you" and review against the principles alone.
- **The change:** a diff, branch, PR or commits. If you weren't told, review the current branch against the branch it was cut from, and say so.
- **Earlier comments,** on a re-review.

## Review it

1. **Bugs.** After your own pass, hunt for bugs yourself, following `find-bugs`. If proving one would take heavy work, such as reproducing it in the running app, hand that suspect to `find-bugs` in a fresh agent, with the change, the goal, any limits you were given, and how far to prove it.
2. **The goal.** Check that everything it asks for is done, and nothing beyond it was added. Fixing the same mistake everywhere it appears is part of the work, not beyond it.
3. **The principles.** Check the change against `principles`. Read the tests that cover the changed code, not only the changed tests, and flag changed behavior that no test would catch breaking.
4. **Earlier comments.** Say whether each was resolved, not resolved, or answered, and whether the answer holds.
5. **Keep what matters.** Keep a finding only if it's a bug, a gap against the goal, or a broken principle that will cost a reader or caller. Drop matters of taste.

Change nothing and post nothing while reviewing. If asked afterward to fix findings, hand the approved ones to `build`.

## Report

Report the way `communication` says, with the verdict as the outcome: ready, meaning nothing must be fixed, or not and why. Then the findings, grouped:

- **Must fix:** blocks landing. The goal not met, security holes, tests that hide a defect, and bugs bad enough to block.
- **Should fix:** worth fixing now, because it will cost later.
- **Optional:** judgment calls, fine to skip.

For each: `path:line`, the problem, why it matters (the goal or principle it misses), and the fix, specific enough to act on without redoing the review. Place each of `find-bugs`'s bugs by how bad it is, keeping its word on how sure it is, and where a bug and a principle finding share a cause, make them one finding. Its "Needs you" items join yours, its unconfirmed leads follow the findings as their own short list, and its cleared list stays out. On a re-review, list each earlier comment and where it stands.
