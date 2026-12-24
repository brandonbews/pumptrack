---
name: find-bugs
description: Find the real bugs in a code change, prove each as far as is cheap, and say how sure you are of each. Use when asked to look for bugs in a change, or when `review` or `pumptrack` calls for it.
---

# Find bugs

**Your goal:** find the bugs that are really there, and show how sure you are of each, so nobody chases a false alarm. Change nothing in the project.

A bug is where the change does something other than what its goal, names or docs promise, security holes included. Style and design belong to `review`.

## Where bugs hide

The ones worth the hunt are where a quick search stops: data other code reads, such as a stored field or an API response; when things run, such as startup, retries or two at once; and the libraries it calls, at the version the project uses.

Try to break the change, not only read it: feed it odd input, run it twice, stop it halfway, or compare it with the old code over many random cases.

## Prove each one

Take each suspect as far as is cheap: trace the bad case step by step until it fails, run a script or test that shows it, or reproduce it in the app. Scripts go in a temp folder. Drop a suspect that tracing shows can't happen. Look for the same mistake elsewhere.

## Report

For each bug: `path:line`, what goes wrong and when, how bad it is, how you proved it, and the fix. List suspects you couldn't settle apart from the rest, each with the cheapest way to settle it.
