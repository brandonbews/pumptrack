# pumptrack

Agent skills that keep your coding agents moving in rhythm and on track, no pedaling required.

Send `pumptrack` any piece of work, from a one-line fix to a project you planned all day. It checks the work is ready, builds it, gets it reviewed and lands it as far as your project says.

A pump track is a loop riders keep moving around without pedaling. Same idea here: the loop carries itself, and your effort goes into a few well-timed inputs.

## How it works

```mermaid
flowchart TD
  work(["any work"]) --> ready["Is it ready?<br/>How big is it?"]
  ready -->|"a big project"| split["split into<br/>pieces"]
  ready -->|"a change"| build["build it and<br/>prove it"]
  ready -->|"a PR"| pr["pull-requests"]
  split -->|"each piece"| build
  build --> review["fresh review"]
  review --> land["land it"]
```

- **It asks before it starts** if the work leaves a decision that's yours.
- **Every build gets a checkout of its own,** so several can run side by side and yours is left alone.
- **An agent that didn't build the change reviews it.** When the change touches stored data, security, money or code that runs at the same time as other code, a second agent hunts only for bugs.
- **Your project says how far work lands:** a commit, a PR or a merge. If it doesn't say, the work stops at ready to push.
- **A big project is split into pieces** that go around the same track, while you keep talking to the session that sent them.

## Get started

1. Clone this repo:

   ```sh
   git clone https://github.com/brandonbews/pumptrack.git
   ```

2. In your project, have your agent follow the setup skill. With Claude Code, where `<clone>` is the path to your clone:

   ```sh
   claude "Read <clone>/skills/setup-pumptrack/SKILL.md and follow it"
   ```

3. Send it some work, such as `/pumptrack Fix the typo in the README`.

Setup installs the skills, then makes sure your project says how it's checked, where work is tracked and how far work lands. It writes down only what's missing, and it's safe to run again.

Good to know:

- It works with any agent that supports [Agent Skills](https://agentskills.io/). The examples use Claude Code.
- `pull-requests` needs a way to act on GitHub as you, such as the GitHub CLI (`gh`) signed in.
- Setup copies the skills into the skills folder of each tool you use. Keep the clone to link them instead, so every change reaches every project. Run setup again to pick up a skill added or removed later.
- A piece of a big project is an agent that starts its own reviewer, so agents nest two deep. Where a tool caps nesting at one, as Codex does by default, the piece reviews itself instead of with fresh eyes.

## The skills

`/pumptrack` covers most work. The others also work on their own, such as `/review` or `/grill`.

| Work | |
|:---|:---|
| `pumptrack` | Takes any piece of work and sees it through to landed |
| `review` | Checks a change against its goal and the principles, and reports what matters |
| `find-bugs` | Finds the real bugs in a change, and says how sure it is of each |
| `pull-requests` | Reviews someone's GitHub PR, or works through the feedback on yours. Nothing goes out in your name until you say so |

| Planning and pausing | |
|:---|:---|
| `grill` | Interviews you about a feature until nothing is open, then writes its tickets |
| `handoff` | Saves what's live before a compact or a clear, for the next session to pick up |

| Ground rules | Used by the other skills |
|:---|:---|
| `principles` | The coding principles builders follow and reviewers judge by |
| `communication` | How agents write to you: the outcome first, then a "Needs you" list |

| Set up | |
|:---|:---|
| `setup-pumptrack` | Installs the skills, and makes sure a project says how to check, track and land work |
| `create-verify-skill` | Writes a skill that proves a change works in your running app. Setup offers it |

## Contributing

Issues and PRs are welcome. [`AGENTS.md`](AGENTS.md) has the project's rules, for you or your agent.

## License

[MIT](LICENSE).

## Credits

- [pstack](https://github.com/cursor/plugins/tree/main/pstack), by [poteto](https://x.com/poteto): principles as short, named rules agents apply, and the ones `principles` adapts; defaults in the skills with sparse per-project overrides; `create-verification-skill`, the model for `create-verify-skill`, and `setup-pstack`, for ending setup by offering it; `blast-radius`'s scale of how sure a claim is, and its habit of looking where a search stops, for `find-bugs`; and `no-comments`, for treating a comment as a sign the code needs rewriting.
- [skills](https://github.com/mattpocock/skills), by [Matt Pocock](https://github.com/mattpocock): `grill-me` and `grilling`, the base of `grill`, and `grill-with-docs` with `domain-modeling`, for its vocabulary moves and glossary; and `setup-matt-pocock-skills`, the model for `setup-pumptrack`.
- [A Philosophy of Software Design](https://web.stanford.edu/~ouster/cgi-bin/book.php), by John Ousterhout: deep modules, small interfaces that hide real work, in the "easy to follow" principle.
- [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/), by Lance Martin at Anthropic: giving an agent the goal, the reasons behind it and what done looks like, instead of requiring it to delegate or handing it a list of steps.
- Studied for how a project's own settings work: [gstack](https://github.com/garrytan/gstack) by Garry Tan, [superpowers](https://github.com/obra/superpowers) by Jesse Vincent, [spec-kit](https://github.com/github/spec-kit) by GitHub, [BMAD](https://github.com/bmad-code-org/BMAD-METHOD) by BMad Code, [Agent OS](https://github.com/buildermethods/agent-os) by Builder Methods, and [OpenSpec](https://github.com/Fission-AI/OpenSpec) by Fission AI.
