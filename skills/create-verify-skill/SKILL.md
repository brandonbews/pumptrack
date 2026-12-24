---
name: create-verify-skill
description: Write a project a skill that starts its app and uses it the way a user does, to prove a change works. Use when agents have no way to prove what a user sees, or when asked for a verify skill.
---

# Create a verify skill

**Your goal:** give the project a skill that any agent, arriving cold, can follow to start the app, use it the way a user does and keep proof that a change works.

Work out how from the repo, using what it already has. Adding a tool, such as a browser driver, needs the user's OK. If the app doesn't start as it is, report that first.

## Write it

Name it `verify-<app>`, in the project's skills folder, where each tool the user works in finds it, with real commands that you've run:

- **Start and stop** a copy of its own, from empty, with its own ports and data, so several can run side by side. If the app can't do that yet, say what's in the way and offer to fix it. Say what copies still share, such as a database.
- **Check it's yours** before using it: it's up, it's running this checkout's code, and this run started it.
- **Use it** through the user's real path, not test-only shortcuts.
- **Keep proof** out of git: the action and its result, and what was stored as well as what was shown.
- **Clean up** only what this run started.

## Map the features

Keep a short index of the main features, one line each, and a file per feature, so an agent reads only the one it needs. Each file says how a user gets there, the steps with their commands, what proves it works, and what would waste a run. Start with three to five, and add one when a change needs it. Correct a file when a run finds it wrong, and keep it to what an agent couldn't work out itself.

## Try it

Follow it once from start to clean up, on one feature, and fix what fails. Then land it the way `pumptrack` says, and add a line to the project's agent instructions saying it's there.
