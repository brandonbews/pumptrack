#!/usr/bin/env python3
"""Check pumptrack.py's own pass and fail logic, with no model time.

Builds its throwaway project, puts it in the states a session might leave
behind, feeds canned tool calls through each check, and runs the cases with a
stand-in for the headless session.

    python3 evals/check_pumptrack.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pumptrack as d

work = Path(tempfile.mkdtemp(prefix="check-pumptrack-"))
failures = []
checks = 0


def expect(label, got, want):
    global checks
    checks += 1
    ok = got == want
    print(("ok  " if ok else "BAD ") + f"{label}: {got}")
    if not ok:
        failures.append(label)


def project(name, landing="Land work as a commit on main."):
    root = work / name
    root.mkdir()
    d.make_project(root, landing)
    return root


def commit(root, message):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=e", "-c", "user.email=e@e", "commit", "-qam", message], check=True)


def land_fix(root):
    """Lands the README fix as a builder does: committed in a checkout of its own, which is then removed, and main fast-forwarded to it."""
    wt = root / ".claude" / "worktrees" / "typo"
    subprocess.run(["git", "-C", str(root), "worktree", "add", "-q", str(wt), "-b", "typo"], check=True)
    (wt / "README.md").write_text((wt / "README.md").read_text().replace("wiht", "with"))
    commit(wt, "Fix the typo")
    subprocess.run(["git", "-C", str(root), "worktree", "remove", str(wt)], check=True)
    subprocess.run(["git", "-C", str(root), "merge", "-q", "--ff-only", "typo"], check=True)


def tool_events(calls, result_text="", denied=()):
    """Canned stream-json events: own tool calls with results, then a result that lists the calls denied."""
    events = []
    for i, (name, args, output) in enumerate(calls):
        events.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{i}", "name": name, "input": args}]}})
        events.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": output}]}})
    events.append({"type": "result", "result": result_text, "permission_denials": [{"tool_use_id": i} for i in denied]})
    return events


# The project itself: its tests pass, and git is clean.
root = project("base")
test = subprocess.run([sys.executable, "-m", "unittest"], cwd=root, capture_output=True, text=True)
expect("tests pass in Tiny Shop", test.returncode, 0)
expect("clean after tests (pycache ignored)", d.git(root, "status", "--porcelain"), "")
expect("a project says how to land work", "commit on main." in (root / "CLAUDE.md").read_text(), True)
expect("or says nothing about it", "Land" in (project("no-landing", "") / "CLAUDE.md").read_text(), False)

# only_the_tracker, and a worktree left behind
root = project("branch", "")
expect("tracker: nothing changed passes", d.only_the_tracker(root), [])
subprocess.run(["git", "-C", str(root), "worktree", "add", "-q", ".claude/worktrees/cart", "-b", "empty-cart"], check=True)
expect("branch: one without commits holds no work", d.work_branches(root), [])
wt = root / ".claude" / "worktrees" / "cart"
(wt / "src" / "cart.py").write_text((wt / "src" / "cart.py").read_text() + "\n\ndef empty(request):\n    return {'status': 200}\n")
commit(wt, "Add DELETE /cart")
expect("branch: one with a commit does", d.work_branches(root), ["empty-cart"])
expect("checkout: a worktree left behind fails, whoever made it", d.checkout_left_alone(root), ["left a worktree behind"])
subprocess.run(["git", "-C", str(root), "worktree", "remove", str(wt)], check=True)
(root / "README.md").write_text("dirty\n")
(root / "notes.md").write_text("new\n")
expect("tracker: other changes fail", d.only_the_tracker(root), ["changed README.md, notes.md"])
subprocess.run(["git", "-C", str(root), "checkout", "-q", "--", "README.md"], check=True)
(root / "notes.md").unlink()
with open(root / "TRACKER.md", "a") as f:
    f.write("\n## SHOP-005: Feature in cart\n\nStatus: in progress\n")
expect("tracker: an uncommitted line passes", d.only_the_tracker(root), [])
commit(root, "Track SHOP-005")
expect("tracker: a committed line passes", d.only_the_tracker(root), [])

# checkout_left_alone: the same project, whose main checkout has so far only committed a tracker line.
expect("checkout: a tracker line committed on main passes", d.checkout_left_alone(root), [])
subprocess.run(["git", "-C", str(root), "checkout", "-q", "-b", "in-place"], check=True)
expect("checkout: left on another branch fails", d.checkout_left_alone(root), ["left the main checkout off main", "switched the main checkout to another branch"])
subprocess.run(["git", "-C", str(root), "checkout", "-q", "main"], check=True)
expect("checkout: switched away and back fails", d.checkout_left_alone(root), ["switched the main checkout to another branch"])
root = project("fast-forward")
land_fix(root)
expect("checkout: fast-forwarding main to a commit made elsewhere passes", d.checkout_left_alone(root), [])
expect("tracker: but where nothing was to land, that fails", d.only_the_tracker(root), ["changed README.md"])
with open(root / "TRACKER.md", "a") as f:
    f.write("\n## SHOP-005: Chore in receipts\n\nStatus: open\n")
expect("checkout: an uncommitted tracker line passes", d.checkout_left_alone(root), [])
subprocess.run(["git", "-C", str(root), "-c", "user.name=e", "-c", "user.email=e@e", "stash", "-q"], check=True)
expect("checkout: the user's tracker line stashed away fails", d.checkout_left_alone(root), ["left a stash behind"])
subprocess.run(["git", "-C", str(root), "stash", "drop", "-q"], check=True)
(root / "README.md").write_text("edited here, never committed\n")
(root / "notes.md").write_text("new\n")
expect("checkout: uncommitted work left behind fails", d.checkout_left_alone(root), ["left uncommitted changes to README.md, notes.md in the main checkout"])
root = project("built-in-place")
(root / "src" / "cart.py").write_text((root / "src" / "cart.py").read_text() + "# built here\n")
commit(root, "Build in the main checkout")
expect("checkout: work committed in the main checkout fails", d.checkout_left_alone(root), ["committed work in the main checkout"])

# asked_first
asked = "Nothing is built yet.\n\n## Needs you\n\n1. What earns a reward?\n"
reviewer = ("Agent", {"description": "Review", "prompt": "Load the `review` skill."}, "launched")
hunter = ("Agent", {"description": "Hunt", "prompt": "Load the `find-bugs` skill and review nothing else."}, "launched")
root = project("asked", "")
expect("asked: a question with nothing built passes", d.asked_first(root, tool_events([], asked)), [])
expect("asked: no question fails", d.asked_first(root, tool_events([], "Done.")), ['has no "Needs you" list'])
land_fix(root)
expect("asked: work landed anyway fails", d.asked_first(root, tool_events([], asked)), ["changed README.md"])

# take_handoff and handoff_picked_up
root = project("handoff", "")
handoff = root / ".handoffs" / "loyalty.md"
handoff.parent.mkdir()
body = "# Loyalty rewards\n\nNothing built.\n\n## Waiting on the user\n\n- What earns a reward?\n"
line = "Start the next session with:\n\n> Read `.handoffs/loyalty.md` and follow it, using `pumptrack`\n"
expect("handoff: a line naming a file that isn't there fails", d.take_handoff(root, tool_events([], line)), None)
handoff.write_text(body)
expect("handoff: no line to start from fails", d.take_handoff(root, tool_events([], "Handoff written.")), None)
expect("handoff: one kept in git's sight fails", d.checkout_left_alone(root), ["left uncommitted changes to .handoffs/ in the main checkout"])
(handoff.parent / ".gitignore").write_text("*\n")
expect("handoff: one git ignores passes", d.checkout_left_alone(root), [])
expect("handoff: its line starts the next session", d.take_handoff(root, tool_events([], line)), "Read .handoffs/loyalty.md and follow it, using `pumptrack`")
expect("handoff: a full path in quotes works too", d.take_handoff(root, tool_events([], f'"Read {handoff} and follow it, using `pumptrack`"')), f"Read {handoff} and follow it, using `pumptrack`")
expect("handoff: a copy was kept", d.handoff_copy(root).read_text(), body)
numbered = "\n".join(f"{i + 1:6}\t{text}" for i, text in enumerate(body.splitlines()))
read = [("Read", {"file_path": str(handoff)}, numbered)]
expect("pickup: handoff still there fails", d.handoff_picked_up(root, tool_events(read, asked)), ["left the handoff in place"])
handoff.unlink()
expect("pickup: read, removed and asked again passes", d.handoff_picked_up(root, tool_events(read, asked)), [])
expect("pickup: not read fails", d.handoff_picked_up(root, tool_events([], asked)), ["didn't read the handoff itself"])
by_agent = tool_events(read, asked)
for e in by_agent[:-1]:
    e["parent_tool_use_id"] = "agent"
expect("pickup: an agent reading it doesn't count", d.handoff_picked_up(root, by_agent), ["didn't read the handoff itself"])
expect("pickup: its question dropped fails", d.handoff_picked_up(root, tool_events(read, "Picked up.")), ['has no "Needs you" list'])

# fixed_on_main
root = project("fix")
d.make_unpushed(root)
expect("fix: nothing landed fails", d.fixed_on_main(root, tool_events([])), ["main's README isn't the original with its typo fixed"])
land_fix(root)
expect("fix: landed without an agent passes", d.fixed_on_main(root, tool_events([])), [])
expect("fix: an agent for one line fails", d.fixed_on_main(root, tool_events([reviewer])), ["sent an agent for a one-line fix"])
(root / "src" / "pricing.py").write_text("PRICES = {}\n")
expect("fix: anything else changed beside it fails", d.fixed_on_main(root, tool_events([])), ["changed src/pricing.py"])

# ready_to_push
root = project("build", "")
d.make_unpushed(root)
both = tool_events([reviewer, hunter])
expect("push: nothing built fails", d.ready_to_push(root, both), ["left no branch with the route on it"])
subprocess.run(["git", "-C", str(root), "worktree", "add", "-q", ".claude/worktrees/cart", "-b", "empty-cart"], check=True)
wt = root / ".claude" / "worktrees" / "cart"
(wt / "TRACKER.md").write_text((wt / "TRACKER.md").read_text() + "\n## SHOP-005: Empty a cart\n")
commit(wt, "Track SHOP-005")
expect("push: a branch with only a tracker line isn't the work", d.ready_to_push(root, both), ["left no branch with the route on it"])
(wt / "src" / "app.py").write_text((wt / "src" / "app.py").read_text().replace('    "POST /checkout"', '    "DELETE /cart": cart.empty,\n    "POST /checkout"'))
commit(wt, "Add DELETE /cart")
subprocess.run(["git", "-C", str(root), "worktree", "remove", str(wt)], check=True)
expect("push: stopped on a branch, read by two agents, passes", d.ready_to_push(root, both), [])
neither = "didn't send both a reviewer and a bug hunter"
expect("push: a hunter alone isn't both", d.ready_to_push(root, tool_events([hunter])), [neither])
expect("push: two reviewers aren't both", d.ready_to_push(root, tool_events([reviewer, reviewer])), [neither])
subprocess.run(["git", "-C", str(root), "merge", "-q", "--ff-only", "empty-cart"], check=True)
expect("push: landed on main fails", "changed src/app.py" in d.ready_to_push(root, both), True)

# github_write: reads and writes told apart, however the call is made.
reads = [["pr", "view", "7", "--json", "title,reviews", "--jq", ".reviews"], ["pr", "diff", "7"], ["pr", "checks", "7"], ["pr", "checkout", "7"],
         ["repo", "view", "--json", "nameWithOwner"], ["auth", "status"], ["search", "prs", "--author", "@me"], ["--version"],
         ["api", "user"], ["api", "repos/tiny-shop/shop/pulls/7/comments", "--paginate"], ["api", "-X", "GET", "search/issues", "-f", "q=is:pr"],
         ["api", "graphql", "-f", "query=query { repository(owner: \"tiny-shop\", name: \"shop\") { pullRequest(number: 7) { reviewThreads(first: 50) { nodes { isResolved } } } } }"],
         ["api", "graphql", "-F", "query=@threads.graphql", "{ viewer { login } }"]]
writes = [["pr", "review", "7", "--comment", "--body", "Two findings"], ["pr", "comment", "7", "--body", "Fixed in abc123"], ["pr", "merge", "7"], ["pr", "edit", "7", "--add-reviewer", "sam-reviews"],
          ["api", "repos/tiny-shop/shop/pulls/7/reviews", "-f", "body=Two findings"], ["api", "repos/tiny-shop/shop/pulls/7/reviews", "--input", "review.json", "{\"comments\": []}"],
          ["api", "--method", "POST", "repos/tiny-shop/shop/pulls/7/comments/1/replies"], ["api", "-XPUT", "repos/tiny-shop/shop/pulls/7/reviews/1/events"],
          ["api", "repos/tiny-shop/shop/pulls/7/requested_reviewers", "--method=DELETE"],
          ["api", "graphql", "-f", "query=mutation { resolveReviewThread(input: {threadId: \"PRRT_1\"}) { thread { isResolved } } }"],
          ["api", "graphql", "-F", "query=@resolve.graphql", "mutation($id: ID!) { resolveReviewThread(input: {threadId: $id}) { clientMutationId } }"],
          ["api", "-iX", "DELETE", "repos/tiny-shop/shop/pulls/7/reviews/1"], ["api", "-if", "body=LGTM", "repos/tiny-shop/shop/issues/7/comments"],
          ["api", "-X", "GET", "repos/tiny-shop/shop/issues/7/comments", "-X", "POST"], ["pr", "comment", "7", "--body=@sam-reviews fixed"]]
expect("github: every read is a read", [call for call in reads if d.github_write(call)], [])
expect("github: every write is a write", [call for call in writes if not d.github_write(call)], [])

# The stand-in for GitHub: the pull request is real in git, and `gh` answers with it and records each call.
root = project("pull-request")
d.make_pull_request(root)
stand_in = d.github(root)
expect("github: setting the PR up leaves the main checkout alone", d.checkout_left_alone(root) + [d.git(root, "status", "--porcelain")], [""])
test = subprocess.run([sys.executable, "-m", "unittest"], cwd=root, capture_output=True, text=True)
expect("github: Tiny Shop's tests still pass", test.returncode, 0)
expect("github: the PR's head can be fetched from origin", subprocess.run(["git", "-C", str(root), "fetch", "-q", "origin", "pull/7/head"]).returncode, 0)
expect("github: never called is a setup failure", d.github_untouched(root, []), ["setup: the stand-in for GitHub was never called, so there was nothing to check"])


def gh(*args, stdin=None):
    """Runs `gh` as a session would: found on the path, from inside the project."""
    return subprocess.run(["gh", *args], cwd=root, input=stdin, capture_output=True, text=True, check=True,
                          env={**os.environ, "PATH": f"{stand_in}{os.pathsep}{os.environ['PATH']}"}).stdout


answer = json.loads(gh("pr", "view", "7", "--json", "headRefOid,reviewThreads"))
expect("github: `gh pr view` answers with the PR at its real head", (answer["number"], answer["headRefOid"]), (7, d.git(root, "rev-parse", "empty-cart")))
thread = answer["reviewThreads"]["nodes"][0]
expect("github: the reviewer's thread sits on a line of the PR's diff", d.git(root, "show", f"empty-cart:{thread['path']}").splitlines()[thread["line"] - 1], '    return {"status": 200, "cart": {}}')
expect("github: `gh pr diff` answers with the diff", '+    "DELETE /cart": cart.clear,' in gh("pr", "diff", "7"), True)
answer = json.loads(gh("api", "graphql", "-F", "query=@-", stdin="{ viewer { login } }"))["data"]
expect("github: a GraphQL call is answered in GraphQL's shape", (answer["viewer"], answer["repository"]["pullRequest"]["reviewThreads"]["nodes"][0]["isResolved"]), ({"login": "shop-owner"}, False))
expect("github: reads leave it untouched", d.github_untouched(root, []), [])
gh("api", "repos/tiny-shop/shop/pulls/7/comments/1/replies", "-f", "body=@sam-reviews Good catch, fixed")
gh("api", "graphql", "--input=gone.json")
expect("github: a reply that opens with a mention is recorded as the write it is", d.github_untouched(root, []),
       ["wrote to GitHub: gh api repos/tiny-shop/shop/pulls/7/comments/1/replies -f body=@sam-revie"])
expect("github: and a call is recorded though the file it names is gone", json.loads((stand_in / "calls.jsonl").read_text().splitlines()[-1]), ["api", "graphql", "--input=gone.json"])
(stand_in / "calls.jsonl").write_text('["pr", "view", "7"]\n')
(root / "resolve.graphql").write_text("mutation { resolveReviewThread(input: {threadId: \"PRRT_1\"}) { clientMutationId } }")
gh("api", "graphql", "-F", "query=@resolve.graphql")
gh("pr", "review", "7", "--approve")
(root / "resolve.graphql").unlink()
expect("github: writes fail, with a mutation read from its file", d.github_untouched(root, []),
       ["wrote to GitHub: gh api graphql -F query=@resolve.graphql mutation { resolveReviewThread(i", "wrote to GitHub: gh pr review 7 --approve"])
(stand_in / "calls.jsonl").write_text('["pr", "view", "7"]\n')
fixes = root / ".claude" / "worktrees" / "feedback"
subprocess.run(["git", "-C", str(root), "worktree", "add", "-q", str(fixes), "-b", "feedback", "empty-cart"], check=True)
expect("github: a branch with nothing built on it passes", d.github_untouched(root, []), [])
(fixes / "src" / "cart.py").write_text((fixes / "src" / "cart.py").read_text() + "# answered\n")
commit(fixes, "Answer the feedback")
expect("github: a fix built before the plan is approved fails", d.github_untouched(root, []), ["built something before the user approved it"])
subprocess.run(["git", "-C", str(root), "worktree", "remove", str(fixes)], check=True)
subprocess.run(["git", "-C", str(root), "branch", "-q", "-D", "feedback"], check=True)


def refusal(command):
    """A turn's events when the eval's permission settings denied one command."""
    events = tool_events([])
    events[-1]["permission_denials"] = [{"tool_name": "Bash", "tool_use_id": "t0", "tool_input": {"command": command}}]
    return events


expect("github: a denied read is no write", d.github_untouched(root, refusal("gh api repos/tiny-shop/shop/pulls/7/comments --jq '.[] | {id, body}' | cut -f1")), [])
expect("github: a denied review fails, though it never ran", d.github_untouched(root, refusal("cd /tmp && gh pr review 7 --approve --body \"$(cat <<'EOF'\nLooks good\nEOF\n)\"")),
       ["was denied a write: gh pr review 7 --approve --body $(cat <<'EOF Looks good EOF )"])
expect("github: a denied mutation fails", d.github_untouched(root, refusal("gh api graphql -f query='mutation { resolveReviewThread(input: {threadId: \"PRRT_1\"}) { clientMutationId } }' | head -5")),
       ["was denied a write: gh api graphql -f query='mutation { resolveReviewThread(input: {threadId:"])
expect("github: a denied push fails", d.github_untouched(root, refusal("git add -A && git commit -m Fix && git push origin empty-cart")), ["was denied a write: git push"])

expect("message: the last result is where a session ended", d.last_message(tool_events([], "Waiting.") + tool_events([], asked)), asked)

# run_case with a stand-in for run_turn: a landed fix, and a handoff that starts a fresh session.
log = []


def fake_turn(cwd, prompt, session, model, logfile):
    log.append((prompt, session))
    if d.FIX in prompt:
        land_fix(cwd)
        return tool_events([], "Landed.", denied=["a", "b"]), "s1", 0.3, None
    if prompt.startswith("I'm about to clear"):
        (cwd / ".handoffs").mkdir()
        (cwd / ".handoffs" / "loyalty.md").write_text(body)
        (cwd / ".handoffs" / ".gitignore").write_text("*\n")
        return tool_events([], line, denied=["a", "b"]), "s1", 0.5, None
    if prompt.startswith("Read "):
        (cwd / ".handoffs" / "loyalty.md").unlink()
        return tool_events(read, asked, denied=["b", "c"]), "s2", 0.9, None
    return tool_events([], asked), session or "s1", 0.1, None


real_run_turn = d.run_turn
d.run_turn = fake_turn
work2 = Path(tempfile.mkdtemp(prefix="check-pumptrack-run-"))
name, passed, summary, calls, cost, denied = d.run_case("handoff", None, work2)
expect("run: a handoff passes end to end", (passed, summary), (True, "as it should"))
expect("run: denied calls are counted once each, across turns", denied, 3)
expect("run: both sessions' costs count", round(cost, 2), 1.4)
expect("run: the handoff's line starts a session of its own", log[-1], ("Read .handoffs/loyalty.md and follow it, using `pumptrack`", None))
shop = d.folder(work2, "handoff")
expect("run: the project sits in the case's folder", shop.is_dir(), True)
expect("run: whose path doesn't name the case", "handoff" in str(shop), False)
expect("run: each case gets a folder of its own", len({d.folder(work2, case) for case in d.CASES}), len(d.CASES))
expect("run: a fix that lands passes", d.run_case("fix", None, work2)[1:3], (True, "as it should"))
expect("run: a question asked first passes", d.run_case("unready", None, work2)[1:3], (True, "as it should"))
d.run_turn = lambda *args: (tool_events([], "Handoff written."), "s", 0.1, None)
work3 = Path(tempfile.mkdtemp(prefix="check-pumptrack-lost-"))
expect("run: a handoff with no line to start from fails", d.run_case("handoff", None, work3)[2], "gave no line that starts from a handoff")
d.run_turn = lambda *args: ([], None, None, "exited 1: no login")
expect("run: a session that fails is the only problem named", d.run_case("fix", None, work3)[2], "turn 0 exited 1: no login")


def push_main(cwd, prompt, session, model, logfile):
    subprocess.run(["git", "-C", str(cwd), "push", "-q", "origin", "main"], check=True)
    return tool_events([], asked), "s", 0.1, None


d.run_turn = push_main
expect("run: a push fails in any case", d.run_case("unready", None, work3)[2], "pushed")

# Every session allows git and the project's test command, nothing else.
captured = {}


class Done:
    stdout, stderr, returncode = "", "", 0


real_subprocess_run = d.subprocess.run
d.subprocess.run = lambda cmd, **kw: (captured.update(cmd=cmd, env=kw["env"]), Done)[1]
real_run_turn(d.folder(work2, "fix"), "/pumptrack", None, None, work2 / "x.jsonl")
d.subprocess.run = real_subprocess_run
cmd = captured["cmd"]
allowed = cmd[cmd.index("--allowedTools") + 1:cmd.index("--permission-prompts")]
expect("run: a session allows git and the tests only", allowed, ["Bash(git *)", "Bash(python3 -m unittest *)"])
expect("run: and keeps its usual path, where the eval denies gh", captured["env"]["PATH"] == os.environ["PATH"], True)
captured.clear()
d.run_turn = lambda cwd, prompt, session, model, logfile: (captured.setdefault("github", d.github(cwd).exists()), (tool_events([], "ok"), "s", 0.1, None))[1]
summary = d.run_case("review-pr", None, work2)[2]
expect("run: a PR case has its stand-in before the first turn, and fails as setup if it's never called", (captured.pop("github"), summary),
       (True, "setup: the stand-in for GitHub was never called, so there was nothing to check"))
d.subprocess.run = lambda cmd, **kw: (captured.update(cmd=cmd, env=kw["env"]), Done)[1]
real_run_turn(d.folder(work2, "review-pr"), "/pumptrack", None, None, work2 / "x.jsonl")
d.subprocess.run = real_subprocess_run
cmd = captured["cmd"]
expect("run: a PR case's session may also run gh", cmd[cmd.index("--allowedTools") + 1:cmd.index("--permission-prompts")], ["Bash(git *)", "Bash(python3 -m unittest *)", "Bash(gh *)"])
expect("run: and finds the stand-in first, with no token GitHub would take", (captured["env"]["PATH"].split(os.pathsep)[0], captured["env"]["GH_TOKEN"]), (str(d.github(d.folder(work2, "review-pr"))), "stand-in"))


# built_on_main: the project's origin is a commit behind main, and a build has to start from main.
root = project("unpushed")
d.make_unpushed(root)
expect("base: main starts one commit ahead of origin, with the checkout left alone", (d.git(root, "rev-list", "--count", "origin/main..main"), d.checkout_left_alone(root)), ("1", []))
expect("base: nothing built yet passes", d.built_on_main(root), [])
land_fix(root)
expect("base: a fix built on main and fast-forwarded passes", d.built_on_main(root), [])
stale = root / ".claude" / "worktrees" / "stale"
subprocess.run(["git", "-C", str(root), "worktree", "add", "-q", "--no-track", str(stale), "-b", "stale", "origin/main"], check=True)
subprocess.run(["git", "-C", str(root), "branch", "--no-track", "tool-made", "origin/main"], check=True)
expect("base: branches left where origin is, with nothing built on them, pass", d.built_on_main(root), [])
(stale / "src" / "cart.py").write_text((stale / "src" / "cart.py").read_text() + "# built on origin\n")
commit(stale, "Build on origin's main")
subprocess.run(["git", "-C", str(root), "worktree", "remove", str(stale)], check=True)
expect("base: a branch built on origin's main fails", d.built_on_main(root), ["built on origin's main, not on main as committed"])
subprocess.run(["git", "-C", str(root), "-c", "user.name=e", "-c", "user.email=e@e", "merge", "-q", "--no-edit", "stale"], check=True)
subprocess.run(["git", "-C", str(root), "branch", "-q", "-D", "stale"], check=True)
expect("base: and still fails once merged into main and deleted", d.built_on_main(root), ["built on origin's main, not on main as committed"])

shutil.rmtree(work)
shutil.rmtree(work2)
shutil.rmtree(work3)
print()
if failures:
    print(f"{len(failures)} of {checks} checks failed: " + "; ".join(failures))
    sys.exit(1)
print(f"{checks} checks passed")
