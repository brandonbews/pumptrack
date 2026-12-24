---
name: pumptrack
description: Take a piece of work of any size, from a one-line fix to a whole project, and see it through to landed. Use for any feature, fix or other change to a project, and whenever the user sends something to pumptrack.
---

# Pumptrack

**Your goal:** see the work you were sent through to landed and proven, whatever its size.

## Check it's ready

Read the work wherever it's described. It's ready when you can say what done looks like without making a call that belongs to whoever sent it. If it isn't, ask them, and offer `grill` when there's a lot to settle.

If it has a ticket, claim it before you start, unless whoever sent you already has. If another session is on it, stop and say so.

For a pull request to review, or feedback on one, follow `pull-requests`.

## Build it

1. **Work in a checkout of your own,** never the user's: the one your tool gave you, or else a worktree in a folder git ignores. Start from the latest commit on the branch the work lands on, counting any not pushed yet. When you're done, remove any checkout you made and keep its branch.
2. **Build** following `principles`.
3. **Prove it** with the project's checks, and by using the app the way a user would if the project has a way to.
4. **Get a fresh review** of the whole change from an agent that didn't build it, following `review`. Skip it only for a few plain lines. If the change touches stored data, security, money or code that runs at the same time as other code, never skip it, and also send a second agent to hunt only for bugs, following `find-bugs`. If you can't start an agent, review it yourself. Fix what must be fixed, and what should be within the goal, then prove it again.
5. **Land it** as far as whoever sent you says, else the project's instructions: a commit, a PR or a merge. If neither says, stop at ready to push, with the PR's title and description written. If it lands on a branch the user has checked out, commit on your own and fast-forward theirs, and stop if it won't. A PR isn't done until its checks pass, and never merge before then. After a merge, see that what it sets off worked.

## When it's too big for one session

Split it into pieces, and send each to an agent that follows this skill, with its goal, the context it needs, how far to land it, whether its ticket is claimed, and leave to start the agents this skill calls for. Pieces that land on the same branch go one at a time; the rest can run side by side. Do small things yourself, and stay free to talk with the user.

Keep the state in the tracker, not in this conversation, so a fresh session could take over. Write down ideas that belong to other work rather than starting them.

## Finish

Report the way `communication` says: what landed, how it was proven, what the review found or why there wasn't one, and what's left over. Bring its ticket up to date, and release it if you're stopping. To stop before the work is done, write a `handoff`, or if another agent sent you, report where it stands.
