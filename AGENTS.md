# pumptrack

Open-source agent skills that see coding work through, from a one-line fix to a whole project.

## Layout

- `skills/<name>/SKILL.md`: one folder per skill. Only these folders get installed, so repo files (README, this file) stay outside `skills/`.
- `evals/`: scripted checks of how the skills behave.

## Rules

- **Keep it light.** Build the smallest thing that works. No files, settings or structure ahead of need, and no designing pieces we aren't about to build. Skills grow in small steps with light prose, so each new instruction is easy to see.
- **Everything in this repo is public.** Nothing from private projects goes in: no internal names, paths, hostnames, client details or secrets. When a skill comes over from a private repo, strip whatever is specific to that project before committing it.
- **Don't name the person working on pumptrack in the repo.** Where a line needs someone, it's "the maintainer" or "the user". A GitHub URL or `owner/repo` slug that something needs in order to work, such as a clone URL, can stay, as can the LICENSE's copyright line.
- **Skills stay portable.** Frontmatter keeps to the [Agent Skills spec](https://agentskills.io/specification), with `name` matching the folder name; a Claude Code-only field needs a good reason. Bodies say what to do in plain terms instead of naming one tool's features. They leave the mechanics, such as running agents in the background, opening a session, waiting on CI or showing a file, to the tool the agent runs in and the user's own instructions, which win where they say how. Wiring for one tool, such as hooks, stays out of the skill folders.
- **Credit what we draw on** in the README's "Credits" section: one line per person or project, saying what we took or learned from it.

## Checks

- `python3 evals/check_pumptrack.py` checks the eval's own pass and fail logic against hand-made states, at no model cost. Run it after any change under `evals/`.
- `python3 evals/pumptrack.py` runs the real eval through Claude Code's headless mode. It needs the `claude` command logged in and costs about $2.40 a run at API prices on Opus 5.6, and more on a larger model, so run it only after changing a skill it checks. One case can run alone, such as `python3 evals/pumptrack.py fix`.
- `python3 evals/planted_bugs.py` counts how many of nine planted bugs `review` and `find-bugs` each find, at about $1 a run at API prices on Opus 5.6. Run it before and after changing either skill, with `--runs 5` when the difference matters. `python3 evals/check_planted_bugs.py` proves the bugs are there, at no model cost; run it after any change to that eval.
- A change to a README diagram gets rendered with mermaid-cli (`mmdc`) to a PNG, and the picture gets looked at before the change lands.

There are no other tests, no linter, no CI and no app to run; the evals do the checking a verify skill would do elsewhere.

## Work and landing

- Work, ideas and open questions are tracked in [tuhdoo](https://github.com/brandonbews/tuhdoo) (repo `pumptrack`), mapped to the private ledger remote `https://github.com/brandonbews/pumptrack-internal.git` so `refs/tuhdoo/data` stays out of this public repo. Without access to that ledger, ideas and bugs go to a GitHub issue.
- Work goes on a branch, and lands as a PR to `main`.
- Commit and push only when the user says so for that piece of work. The maintainer merges.
- A merge sets nothing off.
