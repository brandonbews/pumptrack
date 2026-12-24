---
name: setup-pumptrack
description: Install pumptrack's skills, and make sure a project says how it's checked, where its work is tracked and how far work lands. Use when installing pumptrack, or when asked to set a project up for it or change that setup.
---

# Set up pumptrack

**Your goal:** make sure an agent can work in this project without stopping to ask how. Look first and change nothing, then ask the user everything you couldn't find in one round, then do it.

## The user, once per machine

- **The skills:** copy or link each folder under `skills/` in https://github.com/brandonbews/pumptrack into the skills folder of each tool they use. On a rerun, add what's new, and remove what's gone from there. Ask before replacing or removing any skill, and point out any other that does the same job.
- **Two lines in their own agent instructions,** in each tool, if they agree, since a skill loads only when something says to: "Load the `communication` skill when you start, and talk to me the way it says" and "Load the `pumptrack` skill for any change to a project, and `review` to review one".

## The project

Check that each tool the user works in finds the project's instructions and skills, with one copy linked rather than two kept. Then check that its instructions or docs already say each of these, and that it's true:

- **Checks:** the commands for tests, lint and the rest, and which to run before landing. Run the ones that are safe to, and report any that fail.
- **Work:** where it's tracked.
- **Landing:** how far to take finished work without asking, such as ready to push, an open PR or a merge, and what a merge sets off.
- **The app:** how to start it and use it the way a user does. If agents have no way to, offer `create-verify-skill`.

Write down only what's missing, where the project keeps such things, or in its agent instructions if it has no such place. Show the user the wording first, and ask whether to commit it or keep it out of git. Kept out, it won't reach other checkouts, so put the line pointing to it, with its full path, in the user's own instructions in each tool. Describe the project, not pumptrack: it should make sense to someone who has never heard of these skills.
