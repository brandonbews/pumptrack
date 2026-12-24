---
name: handoff
description: Save a session's live state so the work carries on after a compact or a clear, or in a fresh session. Use when the user asks for a handoff, or says they're about to compact, clear or start fresh.
---

# Handoff

**Your goal:** let whoever comes next, maybe in another tool, pick up where you left off from one file.

1. **Put what lasts in the tracker first:** unfinished work, decisions and open asks. The handoff points to it.
2. **Write the rest to a file named after the work,** in a folder git ignores in the project's main checkout, so every session can see it and none overwrites another's. Say what the work is, what to read first, where things stand, whether its ticket is claimed, what's waiting on the user, and where any unfinished agent's work is. Let running agents finish first, unless they'll survive the clear or the user says not to. End it with "Delete this file once you've picked it up."
3. **Tell the user the line to start with:** "Read <full path> and follow it, using `pumptrack`".
