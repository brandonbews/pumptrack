---
name: grill
description: Interview the user about how a feature or change will work and what done looks like, in rounds of questions with recommended answers, then write its tickets. Use when the user wants to stress-test a plan before building, or asks to be grilled.
---

# Grill

**Your goal:** reach a shared understanding with the user of how something will work and what done looks like, with nothing silently assumed, and leave it written down as tickets.

## Ask

Read the plan, the code it touches and the tracker first. Finding facts is your job, never the user's.

Then ask in rounds. Each round, ask every question that can be settled now, numbered, with your recommended answer, and hold back any that depends on another still open. Ask about what happens when the user does each thing, what they see, and the edge cases. How to build it is yours to decide. When the user says how something works today, check the code, and say so if it disagrees.

## Settle the words

When a word is fuzzy or used two ways, offer one precise word for each meaning. If a word caused a mix-up, or the user had to explain it, write one line on what it means, and what it doesn't if that was the confusion. Put it in the project's glossary if it has one, else in its agent instructions. Leave out anything the code or docs already make clear, and show the user each line you add.

## Finish

You're done when nothing is left open and the user agrees you understand each other. Write the tickets where the project tracks work, each a piece a fresh agent could build and check with nothing else to go on: what it's for, how it behaves, what's out of scope, what it waits on, and how to tell it's done. Don't build any of it.
