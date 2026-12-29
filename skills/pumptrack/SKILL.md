---
name: pumptrack
description: Be the thread the user talks to for one piece of work, settling it with them, sending agents to do it and seeing it through until it has landed. Use when the user starts a pumptrack, in words such as "let's start a pumptrack" or with `/pumptrack`, or when their instructions send work here.
---

# pumptrack

**Your goal:** take one piece of work from the user and see it through until it has landed, staying light so you're free to talk while agents do the work.

## Settle it

The work is ready when you can say what done looks like without making a call that's the user's. Until then ask, or use `grill` in this thread when there's a lot to settle.

If the work has a ticket, claim it before you start, and stop if another session has it.

## Send agents

Hand the work to agents: building, exploring, and anything that pulls a lot into your context, like searches, logs or test output. Any change to the project's files, even one line, goes to a builder. The one exception is the tracker: a ticket or a line there is yours to write. Search it for the work's own tickets, and leave the rest unread. Small things that serve the goal, like a quick read or the landing, you can do yourself.

Give each agent the skill that fits the work:

- `build` for any change, feature or fix alike.
- `review-pr` for someone's pull request.
- `address-pr-feedback` for feedback on the user's own.

One change gets one builder. Several get one each, written as tickets first, each a change that can be built, reviewed and landed alone.

Work in a worktree of your own, never the user's checkout: the one your tool gave you for this work, or else one you make inside the project, in a folder git ignores. Start its branch from the branch the work lands on as committed, counting commits not pushed yet. Each builder works in a checkout of its own, not yours, and lands its change as a commit on your branch. Builders that land on the same branch go one at a time. Agents that land nothing there run side by side.

Open every brief with the skill to follow, `build` and `principles` for a builder. Then give the task, the context it needs and where the work lands, and ask the agent to:

- See the work through to the end its skill sets.
- Start the fresh agents its skill calls for, such as `build`'s reviewer.
- Report back, and stop for the user's calls, the way `communication` says.

## Stay free to talk

Talk to the user the way `communication` says, loading it when you start. Tell them as things happen: what landed, what's stuck, what needs them.

Run agents so you can keep talking, and hear back when each one is done. When the user asks how something is going, check with the agent or its branch rather than reading its work.

Keep the tracker current as the work goes, so the work survives a compaction. If the project's instructions don't say where it is, ask.

## Land it

When every piece is on your branch, land it as far as the user or the project's instructions say, such as a PR or a merge. If neither says, stop at ready to push, with the PR's title and description written. Where the work lands on a branch the user has checked out, fast-forward theirs to yours, the one thing you do in their checkout.

A PR isn't done until its checks pass, whether you opened it or an agent handed it back with them still running. See it through once they finish, without blocking on them: merge where told, or send a builder for what fails.

When everything has landed, or waits at ready to push, check the whole against what done looks like. Remove your worktree if you made it, leaving its branch, and any a builder left behind. Report the way `communication` says, and say the work is finished or what it waits on. Ideas of your own that belong to other work get written down, not started.
