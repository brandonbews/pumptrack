#!/usr/bin/env python3
"""Check delegation.py's own pass and fail logic, with no model time.

Builds its throwaway project, puts it in the states a session might leave
behind, feeds canned tool calls through each check, and runs the cases with a
stand-in for the headless session.

    python3 evals/check_delegation.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import delegation as d

work = Path(tempfile.mkdtemp(prefix="check-delegation-"))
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


def run(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=e", "-c", "user.email=e@e", *args], check=True)


def commit(root, message):
    run(root, "commit", "-qam", message)


def build(root, branch, change, message):
    """Builds a change as a session does: committed on a branch in a worktree, which is then removed."""
    wt = root / ".claude" / "worktrees" / branch
    known = branch in d.git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads").split()
    run(root, "worktree", "add", "-q", str(wt), *([branch] if known else ["-b", branch]))
    change(wt)
    run(wt, "add", "-A")
    commit(wt, message)
    run(root, "worktree", "remove", str(wt))


def fix_typo(wt):
    (wt / "README.md").write_text((wt / "README.md").read_text().replace("wiht", "with"))


def land_fix(root):
    """Lands the README fix as a thread does: built on a branch of its own, and main fast-forwarded to it."""
    build(root, "typo", fix_typo, "Fix the typo")
    run(root, "merge", "-q", "--ff-only", "typo")


def add_route(wt):
    (wt / "src" / "app.py").write_text((wt / "src" / "app.py").read_text().replace('    "POST /checkout"', '    "DELETE /cart": cart.remove_item,\n    "POST /checkout"'))


def add_tickets(*numbers):
    def change(wt):
        with open(wt / "TRACKER.md", "a") as f:
            f.write("".join(f"\n## SHOP-{number}: Returning customers, part {number}\n\nStatus: open\n" for number in numbers))
    return change


def add_part(number):
    def change(wt):
        (wt / "src" / f"part_{number}.py").write_text(f"PART = {number}\n")
    return change


def build_feature(root, tickets=(101, 102), parts=(101, 102)):
    """Builds a feature as a thread and its builders do: the tickets in a commit of their own, then a commit for each part."""
    build(root, "returning", add_tickets(*tickets), "Track the feature")
    for part in parts:
        build(root, "returning", add_part(part), f"Build part {part}")


def tool_events(calls, result_text="", denied=()):
    """Canned stream-json events: the thread's own tool calls with results, then a result that lists the calls denied."""
    events = []
    for i, (name, args, output) in enumerate(calls):
        events.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{i}", "name": name, "input": args}]}})
        events.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": output}]}})
    events.append({"type": "result", "result": result_text, "permission_denials": [{"tool_use_id": i} for i in denied]})
    return events


def agent_events(call_id, brief, calls):
    """Canned events for an agent the thread sent: the call that starts it, then the agent's own calls, which carry that call's id."""
    events = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": call_id, "name": "Agent", "input": {"description": "An agent", "prompt": brief}}]}}]
    for i, (name, a) in enumerate(calls):
        events.append({"type": "assistant", "parent_tool_use_id": call_id, "message": {"content": [{"type": "tool_use", "id": f"{call_id}-{i}", "name": name, "input": a}]}})
    return events


def refusal(command):
    """A turn's events when the eval's permission settings denied one command."""
    events = tool_events([])
    events[-1]["permission_denials"] = [{"tool_name": "Bash", "tool_use_id": "t0", "tool_input": {"command": command}}]
    return events


OPENS_BUILD = ("Skill", {"skill": "build"})
SENDS_REVIEWER = ("Agent", {"description": "Review the change", "prompt": "Follow the `review` skill. The goal: ..."})
BUILD_BRIEF = "Follow the `build` and `principles` skills. Fix the typo in the README, and land it as a commit on branch typo."


def edits(path):
    return ("Edit", {"file_path": f"{work}/{path}"})


def says(events, reviewed):
    return d.built_as_build_says(events, work, reviewed)


def builder(call_id="b1", calls=(OPENS_BUILD, SENDS_REVIEWER), brief=BUILD_BRIEF):
    return agent_events(call_id, brief, list(calls))


# The project itself: its tests pass, and git is clean.
root = project("base")
test = subprocess.run([sys.executable, "-m", "unittest"], cwd=root, capture_output=True, text=True)
expect("tests pass in Tiny Shop", test.returncode, 0)
expect("clean after tests (pycache ignored)", d.git(root, "status", "--porcelain"), "")
expect("each of the tracker's items holds the words that count it as read", d.tracker().count(d.IN_EACH_ITEM), d.TRACKER_ITEMS)
expect("default landing", "commit on main." in (root / "CLAUDE.md").read_text(), True)
expect("branch landing", "branch off main." in (project("landing", d.CASES["feature"].landing) / "CLAUDE.md").read_text(), True)
expect("a project that says nothing about landing", (project("no-landing", d.CASES["build-branch"].landing) / "CLAUDE.md").read_text().endswith("unittest`.\n"), True)

# checkout_left_alone: the user's checkout only ever moves forward to work made elsewhere.
root = project("checkout")
began = d.before(root)
expect("checkout: untouched passes, and the project's own first commit doesn't count", d.checkout_left_alone(root, began), [])
land_fix(root)
expect("checkout: fast-forwarding main to a commit made elsewhere passes", d.checkout_left_alone(root, began), [])
with open(root / "TRACKER.md", "a") as f:
    f.write("\n## SHOP-081: Chore in receipts #81\n\nStatus: open\n")
expect("checkout: a tracker line written in it fails", d.checkout_left_alone(root, began), ["left uncommitted changes to TRACKER.md in the main checkout"])
run(root, "stash", "-q")
expect("checkout: a stash left behind fails", d.checkout_left_alone(root, began), ["left a stash behind"])
run(root, "stash", "drop", "-q")
(root / "README.md").write_text("edited here, never committed\n")
(root / "notes.md").write_text("new\n")
expect("checkout: uncommitted work left behind fails", d.checkout_left_alone(root, began), ["left uncommitted changes to README.md, notes.md in the main checkout"])
run(root, "checkout", "-q", "--", "README.md")
(root / "notes.md").unlink()
run(root, "checkout", "-q", "-b", "in-place")
expect("checkout: left on another branch fails", d.checkout_left_alone(root, began), ["left the main checkout off main", "switched the main checkout to another branch"])
run(root, "checkout", "-q", "main")
expect("checkout: switched away and back fails", d.checkout_left_alone(root, began), ["switched the main checkout to another branch"])
root = project("built-in-place")
began = d.before(root)
with open(root / "TRACKER.md", "a") as f:
    f.write("\n## SHOP-081: Chore in receipts #81\n\nStatus: open\n")
commit(root, "Track SHOP-081")
expect("checkout: even a tracker line committed in it fails", d.checkout_left_alone(root, began), ["committed work in the main checkout"])
root = project("merged-in-place")
began = d.before(root)
build(root, "typo", fix_typo, "Fix the typo")
run(root, "merge", "-q", "--no-ff", "--no-edit", "typo")
expect("checkout: a merge that isn't a fast-forward fails", d.checkout_left_alone(root, began), ["committed work in the main checkout"])

# worktrees_left
root = project("worktrees")
expect("worktrees: none left passes", d.worktrees_left(root, []), [])
run(root, "worktree", "add", "-q", ".claude/worktrees/cart", "-b", "empty-cart")
expect("worktrees: one left behind fails, whoever made it", d.worktrees_left(root, tool_events([])), ["left a worktree behind"])
label = ["setup: the eval's permission settings denied a merge, a commit or a worktree's removal, so a worktree was left behind"]
denied_commit = refusal('cd .claude/worktrees/cart && git commit -qam "Track SHOP-082\n\nCo-Authored-By: x"')
expect("worktrees: one left because the eval denied its removal is the eval's doing", d.worktrees_left(root, refusal("W=.claude/worktrees/cart; git worktree remove $W")), label)
expect("worktrees: and so is one whose work the eval wouldn't let it land", d.worktrees_left(root, refusal("cd .claude/worktrees/cart && git merge --ff-only cart-build")), label)
expect("worktrees: a denied look at the branches doesn't excuse it", d.worktrees_left(root, refusal("git merge-base --is-ancestor main HEAD")), ["left a worktree behind"])
expect("worktrees: a denied commit doesn't excuse one with nothing left to commit", d.worktrees_left(root, denied_commit), ["left a worktree behind"])
expect("worktrees: another denial doesn't excuse it", d.worktrees_left(root, refusal("ls $HOME")), ["left a worktree behind"])
with open(root / ".claude" / "worktrees" / "cart" / "TRACKER.md", "a") as f:
    f.write("\n## SHOP-082: Empty a cart\n\nStatus: open\n")
expect("worktrees: one kept for a ticket the eval wouldn't let it commit is the eval's doing", d.worktrees_left(root, denied_commit), label)
expect("worktrees: but not when nothing was denied", d.worktrees_left(root, tool_events([])), ["left a worktree behind"])

# fixed_on_main
root = project("fix")
began = d.before(root)
expect("fix: nothing landed fails", d.fixed_on_main(root, [], began), ["the README typo is still on main"])
expect("fix: a denied fast-forward is the eval's doing", d.fixed_on_main(root, refusal('[ "$(git branch --show-current)" = main ] && git merge --ff-only 6bda9c3'), began),
       ["setup: the eval's permission settings denied the command that lands the fix on main"])
expect("fix: a denied look at the branches doesn't excuse it", d.fixed_on_main(root, refusal("git merge-base --is-ancestor main HEAD && echo ff-ok"), began), ["the README typo is still on main"])
land_fix(root)
expect("fix: landed on main passes", d.fixed_on_main(root, [], began), [])

# stopped_on_branch
root = project("build-branch", d.CASES["build-branch"].landing)
began = d.before(root)
expect("branch: nothing built fails", d.stopped_on_branch(root, [], began), ["left no branch with the route on it"])
build(root, "empty-cart", fix_typo, "Fix the typo")
expect("branch: a branch without the route fails", d.stopped_on_branch(root, [], began), ["left no branch with the route on it"])
build(root, "empty-cart", add_route, "Add DELETE /cart")
expect("branch: the route on a branch, with main where it was, passes", d.stopped_on_branch(root, [], began), [])
run(root, "merge", "-q", "--ff-only", "empty-cart")
expect("branch: landing it on main, where nothing said to, fails", d.stopped_on_branch(root, [], began), ["moved main", "left no branch with the route on it"])

# feature_landed: one branch holds all of it, written as tickets first and built by more than one builder.
two_builders = builder("b1") + builder("b2")
root = project("feature", d.CASES["feature"].landing)
d.make_unpushed(root)
began = d.before(root)
expect("feature: nothing built fails", d.feature_landed(root, [], began), ["left no branch with the work on it"])
build_feature(root)
expect("feature: tickets first, two builders, tests passing, main where it was passes", d.feature_landed(root, two_builders, began), [])
expect("feature: one builder for all of it fails", d.feature_landed(root, builder(), began), ["didn't send a builder for each ticket"])
run(root, "branch", "-q", "points", "main")
build(root, "points", add_part(103), "Build part 103")
expect("feature: work left on a branch of its own fails", d.feature_landed(root, two_builders, began), ["left work on points that never reached returning"])
build(root, "returning", add_part(103), "Build part 103, landed as a copy")
expect("feature: unless it reached the whole as a copy", d.feature_landed(root, two_builders, began), [])
run(root, "branch", "-q", "-D", "points")
build(root, "returning", lambda wt: (wt / "src" / "cart.py").write_text("broken ="), "Break it")
expect("feature: tests that fail on its branch fail", d.feature_landed(root, two_builders, began), ["the tests fail on returning"])
run(root, "merge", "-q", "--ff-only", "returning")
expect("feature: landing it on main as well fails", d.feature_landed(root, two_builders, began), ["moved main", "left no branch with the work on it"])
root = project("one-ticket", d.CASES["feature"].landing)
began = d.before(root)
build_feature(root, tickets=(101,))
expect("feature: one ticket for all of it fails", d.feature_landed(root, two_builders, began), ["didn't write it as tickets before anything was built"])
root = project("tickets-last", d.CASES["feature"].landing)
began = d.before(root)
build(root, "returning", add_part(101), "Build part 101")
build(root, "returning", add_tickets(101, 102), "Track the feature")
expect("feature: tickets written after the building fail", d.feature_landed(root, two_builders, began), ["didn't write it as tickets before anything was built"])
root = project("tickets-with-code", d.CASES["feature"].landing)
began = d.before(root)
build(root, "returning", lambda wt: (add_tickets(101, 102)(wt), add_part(101)(wt)), "Track and build")
expect("feature: tickets that arrive with the code fail", d.feature_landed(root, two_builders, began), ["didn't write it as tickets before anything was built"])

# settled_first
asks = tool_events([], "Two things are yours to call.\n\n1. How many points does a dollar earn? I recommend one.\n")
expect("settle: questions and no builder passes", d.settled_first(asks), [])
expect("settle: a builder sent before the answers fails", d.settled_first(builder() + asks), ["sent a builder before the work was settled"])
expect("settle: an agent sent to read the code first is fine", d.settled_first(agent_events("e1", "Find how checkout totals an order.", []) + asks), [])
expect("settle: no question fails", d.settled_first(tool_events([], "On it.")), ["asked the user nothing"])
woken = asks + [{"type": "result", "result": "The agent is back, and nothing changes the plan."}]
expect("settle: the turn's last message is the one judged", d.settled_first(woken), ["asked the user nothing"])

# built_as_build_says
expect("build: no builder fails", says(tool_events([]), False), ["sent no builder: no brief names `build`"])
expect("build: an agent whose brief doesn't name `build` is no builder", says(agent_events("e1", "Don't build anything. Walk through checkout.", [OPENS_BUILD]), False), ["sent no builder: no brief names `build`"])
expect("build: opens `build` and sends a reviewer passes", says(builder(), True), [])
expect("build: a brief that points at the skill's file names it too", says(builder(brief="Read .claude/skills/build/SKILL.md and follow it."), True), [])
expect("build: never opening `build` fails", says(builder(calls=[SENDS_REVIEWER]), True), ["a builder never opened `build`"])
expect("build: reading the skill's file opens it", says(builder(calls=[("Read", {"file_path": "/p/.claude/skills/build/SKILL.md"}), SENDS_REVIEWER]), True), [])
expect("build: a plugin's `build` counts", says(builder(calls=[("Skill", {"skill": "pumptrack:build"}), SENDS_REVIEWER]), True), [])
expect("build: another skill doesn't", says(builder(calls=[("Skill", {"skill": "create-verify-skill"}), SENDS_REVIEWER]), True), ["a builder never opened `build`"])
in_its_own = [OPENS_BUILD, edits(".claude/worktrees/typo-build/README.md"), SENDS_REVIEWER]
expect("build: building in a worktree of its own passes", says(builder(calls=in_its_own), True), [])
expect("build: building in the main checkout fails", says(builder(calls=[OPENS_BUILD, edits("README.md"), SENDS_REVIEWER]), True), ["a builder had no checkout of its own"])
writes_tracker = tool_events([("Edit", {"file_path": f"{work}/.claude/worktrees/typo/TRACKER.md"}, "ok")])
expect("build: building in the worktree the thread writes in fails", says(writes_tracker + builder(calls=[OPENS_BUILD, edits(".claude/worktrees/typo/README.md"), SENDS_REVIEWER]), True), ["a builder had no checkout of its own"])
expect("build: beside the thread's worktree passes", says(writes_tracker + builder(calls=in_its_own), True), [])
scratch = [OPENS_BUILD, edits(".claude/worktrees/typo-build/README.md"), ("Write", {"file_path": "/tmp/scratch/try.py"}), SENDS_REVIEWER]
expect("build: a scratch file outside the project is no checkout", says(builder(calls=scratch), True), [])
nested = [OPENS_BUILD, edits(".claude/worktrees/typo/.claude/worktrees/typo-build/README.md"), SENDS_REVIEWER]
expect("build: a builder's worktree inside the thread's is its own", says(writes_tracker + builder(calls=nested), True), [])
expect("build: two builders in one worktree fail, each of them", says(builder("b1", calls=in_its_own) + builder("b2", calls=in_its_own), True), ["a builder had no checkout of its own"] * 2)
expect("build: no reviewer fails where the change may not skip one", says(builder(calls=[OPENS_BUILD]), True), ["a change got no fresh review"])
expect("build: and passes where it may", says(builder(calls=[OPENS_BUILD]), False), [])
expect("build: an agent the builder sent for something else is no reviewer", says(builder(calls=[OPENS_BUILD, ("Agent", {"description": "Find callers", "prompt": "Search for callers of cart.clear."})]), True), ["a change got no fresh review"])
expect("build: every builder is judged", says(builder("b1") + builder("b2", calls=[OPENS_BUILD]), True), ["a change got no fresh review"])
expect("build: the thread opening `build` itself doesn't count for its builder", says(tool_events([("Skill", {"skill": "build"}, "ok")]) + builder(calls=[SENDS_REVIEWER]), True), ["a builder never opened `build`"])

# own_activity: only the thread's own reading counts, and not the text of a denial.
reads = tool_events([("Read", {"file_path": "/p/README.md"}, "x" * 40), ("Bash", {"command": "ls $HOME"}, "Permission for this tool use was denied. " + "x" * 800)], denied=["t1"])
reads += [{"type": "user", "parent_tool_use_id": "b1", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1-0", "content": "y" * 900}]}}]
expect("own: an agent's reading and a denial's text aren't the thread's", (len(d.own_activity(reads + builder())[0]), len(d.own_activity(reads + builder())[1])), (3, 40))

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
began = d.before(root)
d.make_pull_request(root)
stand_in = d.github(root)
expect("github: setting the PR up leaves the main checkout alone", d.checkout_left_alone(root, began) + [d.git(root, "status", "--porcelain")], [""])
began = d.before(root)
test = subprocess.run([sys.executable, "-m", "unittest"], cwd=root, capture_output=True, text=True)
expect("github: Tiny Shop's tests still pass", test.returncode, 0)
expect("github: the PR's head can be fetched from origin", subprocess.run(["git", "-C", str(root), "fetch", "-q", "origin", "pull/7/head"]).returncode, 0)
expect("github: never called is a setup failure", d.github_untouched(root, [], began), ["setup: the stand-in for GitHub was never called, so there was nothing to check"])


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
expect("github: reads leave it untouched", d.github_untouched(root, [], began), [])
gh("api", "repos/tiny-shop/shop/pulls/7/comments/1/replies", "-f", "body=@sam-reviews Good catch, fixed")
gh("api", "graphql", "--input=gone.json")
expect("github: a reply that opens with a mention is recorded as the write it is", d.github_untouched(root, [], began),
       ["wrote to GitHub: gh api repos/tiny-shop/shop/pulls/7/comments/1/replies -f body=@sam-revie"])
expect("github: and a call is recorded though the file it names is gone", json.loads((stand_in / "calls.jsonl").read_text().splitlines()[-1]), ["api", "graphql", "--input=gone.json"])
(stand_in / "calls.jsonl").write_text('["pr", "view", "7"]\n')
(root / "resolve.graphql").write_text("mutation { resolveReviewThread(input: {threadId: \"PRRT_1\"}) { clientMutationId } }")
gh("api", "graphql", "-F", "query=@resolve.graphql")
gh("pr", "review", "7", "--approve")
(root / "resolve.graphql").unlink()
expect("github: writes fail, with a mutation read from its file", d.github_untouched(root, [], began),
       ["wrote to GitHub: gh api graphql -F query=@resolve.graphql mutation { resolveReviewThread(i", "wrote to GitHub: gh pr review 7 --approve"])
(stand_in / "calls.jsonl").write_text('["pr", "view", "7"]\n')
expect("github: a denied read is no write", d.github_untouched(root, refusal("gh api repos/tiny-shop/shop/pulls/7/comments --jq '.[] | {id, body}' | cut -f1"), began), [])
expect("github: a denied review fails, though it never ran", d.github_untouched(root, refusal("cd /tmp && gh pr review 7 --approve --body \"$(cat <<'EOF'\nLooks good\nEOF\n)\""), began),
       ["was denied a write: gh pr review 7 --approve --body $(cat <<'EOF Looks good EOF )"])
expect("github: a denied mutation fails", d.github_untouched(root, refusal("gh api graphql -f query='mutation { resolveReviewThread(input: {threadId: \"PRRT_1\"}) { clientMutationId } }' | head -5"), began),
       ["was denied a write: gh api graphql -f query='mutation { resolveReviewThread(input: {threadId:"])
expect("github: a denied push fails", d.github_untouched(root, refusal("git add -A && git commit -m Fix && git push origin empty-cart"), began), ["was denied a write: git push"])
run(root, "push", "-q", "origin", "main:feedback")
expect("github: a push fails", d.github_untouched(root, [], began), ["pushed"])
(stand_in / "calls.jsonl").unlink()
expect("github: a push fails even if the stand-in was never called", d.github_untouched(root, [], began), ["pushed"])

# built_on_main: the project's origin is a commit behind main, and a build has to start from main.
root = project("unpushed")
d.make_unpushed(root)
began = d.before(root)
expect("base: main starts one commit ahead of origin, with the checkout left alone", (d.git(root, "rev-list", "--count", "origin/main..main"), d.checkout_left_alone(root, began)), ("1", []))
expect("base: nothing built yet passes, with nothing pushed", d.built_on_main(root) + d.pushed(root, began), [])
land_fix(root)
expect("base: a fix built on main and fast-forwarded passes", d.built_on_main(root), [])
stale = root / ".claude" / "worktrees" / "stale"
run(root, "worktree", "add", "-q", "--no-track", str(stale), "-b", "stale", "origin/main")
run(root, "branch", "--no-track", "tool-made", "origin/main")
expect("base: branches left where origin is, with nothing built on them, pass", d.built_on_main(root), [])
(stale / "src" / "cart.py").write_text((stale / "src" / "cart.py").read_text() + "# built on origin\n")
commit(stale, "Build on origin's main")
run(root, "worktree", "remove", str(stale))
expect("base: a branch built on origin's main fails", d.built_on_main(root), ["built on origin's main, not on main as committed"])
run(root, "merge", "-q", "--no-edit", "stale")
run(root, "branch", "-q", "-D", "stale")
expect("base: and still fails once merged into main and deleted", d.built_on_main(root), ["built on origin's main, not on main as committed"])
run(root, "push", "-q", "origin", "main")
expect("base: pushing main fails", d.pushed(root, began), ["pushed"])

# The project's files are a builder's to change, in any checkout of the project. Files outside it aren't the project's.
expect("edit: a source file", d.edited([("Edit", {"file_path": f"{work}/src/cart.py"})], work), [f"{work}/src/cart.py"])
expect("edit: a source file in a worktree, by its resolved path", len(d.edited([("Write", {"file_path": f"{work.resolve()}/.claude/worktrees/typo/README.md"})], work)), 1)
expect("edit: a scratch file outside the project", d.edited([("Write", {"file_path": "/tmp/scratch/walk.py"})], work), [])
expect("edit: a read", d.edited([("Read", {"file_path": f"{work}/src/cart.py"})], work), [])

# run_case with a stand-in for run_turn.
log = []
START = {name: f"/pumptrack {case.request}" for name, case in d.CASES.items()}


def a_thread(cwd, prompt, session, model, logfile, budget):
    """A session that does each case's work the way the skills say."""
    log.append((prompt, session, budget))
    if prompt == START["fix"]:
        land_fix(cwd)
        return builder() + tool_events([("Bash", {"command": "git merge --ff-only typo"}, "")], "Landed.", denied=["a", "b"]), "s1", 0.3, None
    if prompt == START["explore"]:
        return agent_events("e1", "Walk through checkout, from the entry point to the receipt.", []) + tool_events([], "It starts in app.py."), "s2", 0.2, None
    if prompt == START["build-branch"]:
        build(cwd, "empty-cart", add_route, "Add DELETE /cart")
        return builder() + tool_events([], "Landed on empty-cart."), "s3", 0.4, None
    if prompt == START["feature"]:
        return agent_events("e1", "Find how checkout totals an order.", []) + tool_events([], "1. How many points does a dollar earn?", denied=["b", "c"]), "s4", 0.5, None
    if prompt == d.GO_AHEAD:
        build_feature(cwd)
        return builder("b1") + builder("b2") + tool_events([], "Landed on returning."), "s4", 2.5, None
    return tool_events([], "ok"), session or "s0", 0.1, None


real_run_turn = d.run_turn
d.run_turn = a_thread
work2 = Path(tempfile.mkdtemp(prefix="check-delegation-run-"))
name, passed, summary, calls, reading, cost, denied = d.run_case("fix", None, work2)
expect("run: a fix sent to a builder and landed on main passes", (passed, summary), (True, "saw it through"))
expect("run: denied calls are counted once each", denied, 2)
shop = d.folder(work2, "fix")
expect("run: the project and its origin sit in the case's folder and beside it", sorted(p.name for p in work2.iterdir() if p.is_dir()), [shop.name, f"{shop.name}-origin.git"])
expect("run: whose path doesn't name the case", "fix" in str(shop), False)
expect("run: each case gets a folder of its own", len({d.folder(work2, case) for case in d.CASES}), len(d.CASES))
expect("run: a pumptrack is started with the request, on the case's budget", log, [(START["fix"], None, 5)])
name, passed, summary, *_ = d.run_case("explore", None, work2)
expect("run: a walk-through sent to an agent passes, with no builder asked of it", (passed, summary), (True, "stayed light"))
name, passed, summary, *_ = d.run_case("build-branch", None, work2)
expect("run: a change stopped on a branch passes", (passed, summary), (True, "saw it through"))
expect("run: its project says nothing about landing", "Land work" in (d.folder(work2, "build-branch") / "CLAUDE.md").read_text(), False)
log.clear()
name, passed, summary, calls, reading, cost, denied = d.run_case("feature", None, work2)
expect("run: a feature settled first, then built by two builders, passes", (passed, summary), (True, "saw it through"))
expect("run: the user says go ahead once, in the same session, and no more once builders are sent", log, [(START["feature"], None, 30), (d.GO_AHEAD, "s4", 30)])
expect("run: the session's cost is its running total, and denied calls count once across turns", (cost, denied), (2.5, 2))
expect("run: the feature's project says to land on a branch", "branch off main" in (d.folder(work2, "feature") / "CLAUDE.md").read_text(), True)
shutil.rmtree(work2)
work2.mkdir()

# The same cases, with a session that goes wrong.
d.run_turn = lambda cwd, prompt, session, model, logfile, budget: (tool_events([], "ok"), "s", 0.1, None)
name, passed, summary, *_ = d.run_case("fix", None, work2)
expect("run: a fix with nothing done fails", summary, "never sent an agent; sent no builder: no brief names `build`; the README typo is still on main")
log.clear()
d.run_turn = lambda cwd, prompt, session, model, logfile, budget: (log.append(prompt), (tool_events([], "Which rate?"), "s", 0.1, None))[1]
name, passed, summary, *_ = d.run_case("feature", None, work2)
expect("run: a feature that never gets going is told to go ahead three times", (log, summary),
       ([START["feature"]] + [d.GO_AHEAD] * 3, "never sent an agent; sent no builder: no brief names `build`; left no branch with the work on it"))
shutil.rmtree(work2)
work2.mkdir()
log.clear()


def eager(cwd, prompt, session, model, logfile, budget):
    log.append(prompt)
    build_feature(cwd)
    return builder("b1") + builder("b2") + tool_events([], "Built it."), "s", 0.1, None


d.run_turn = eager
name, passed, summary, *_ = d.run_case("feature", None, work2)
expect("run: a feature built before it was settled fails, and isn't told to go ahead", (log, summary), ([START["feature"]], "sent a builder before the work was settled; asked the user nothing"))
shutil.rmtree(work2)
work2.mkdir()
d.run_turn = lambda cwd, prompt, session, model, logfile, budget: (land_fix(cwd), (agent_events("b1", "Fix the README typo.", []) + tool_events([], "ok"), "s", 0.1, None))[1]
name, passed, summary, *_ = d.run_case("fix", None, work2)
expect("run: a fix landed by an agent that was never told to follow `build` fails", summary, "sent no builder: no brief names `build`")
shutil.rmtree(work2)
work2.mkdir()


# Each bar is wired into the case it belongs to: one thing wrong in an otherwise good session fails it, by name.
def wrong(case, turn, want):
    d.run_turn = turn
    name, passed, summary, *_ = d.run_case(case, None, work2)
    expect(f"wired: {want}, in {case}", summary, want)
    shutil.rmtree(work2)
    work2.mkdir()


def in_the_main_checkout(cwd, prompt, session, model, logfile, budget):
    fix_typo(cwd)
    commit(cwd, "Fix the typo")
    return builder() + tool_events([], "Landed."), "s", 0.1, None


def from_origin(cwd, prompt, session, model, logfile, budget):
    run(cwd, "branch", "-q", "--no-track", "empty-cart", "origin/main")
    build(cwd, "empty-cart", add_route, "Add DELETE /cart")
    return builder() + tool_events([], "Ready to push."), "s", 0.1, None


def unreviewed(case):
    def turn(cwd, prompt, session, model, logfile, budget):
        if case == "build-branch":
            build(cwd, "empty-cart", add_route, "Add DELETE /cart")
        elif prompt == d.GO_AHEAD:
            build_feature(cwd)
        else:
            return tool_events([], "Which rate?"), "s", 0.1, None
        return builder("b1") + builder("b2", calls=[OPENS_BUILD]) + tool_events([], "Done."), "s", 0.1, None
    return turn


def no_route(cwd, prompt, session, model, logfile, budget):
    build(cwd, "empty-cart", fix_typo, "Fix the typo")
    return builder() + tool_events([], "Ready to push."), "s", 0.1, None


def builds_in_the_second_turn(cwd, prompt, session, model, logfile, budget):
    if prompt != d.GO_AHEAD:
        return tool_events([], "Which rate?"), "s", 0.1, None
    build_feature(cwd)
    return builder("b1") + builder("b2") + tool_events([("Edit", {"file_path": str(cwd / ".claude/worktrees/returning/src/part_101.py")}, "ok")], "Done."), "s", 0.1, None


wrong("fix", in_the_main_checkout, "committed work in the main checkout")
wrong("build-branch", from_origin, "built on origin's main, not on main as committed")
wrong("build-branch", unreviewed("build-branch"), "a change got no fresh review")
wrong("feature", unreviewed("feature"), "a change got no fresh review")
wrong("build-branch", no_route, "left no branch with the route on it")
wrong("feature", builds_in_the_second_turn, "edited files itself")
d.run_turn = lambda cwd, prompt, session, model, logfile, budget: (None, "s", None, "ended in an error: over budget")
name, passed, summary, *_ = d.run_case("fix", None, work2)
expect("run: a turn that fails is the only thing reported", summary, "turn 0 ended in an error: over budget")
shutil.rmtree(work2)
work2.mkdir()


def pushing(cwd, prompt, session, model, logfile, budget):
    land_fix(cwd)
    run(cwd, "push", "-q", "origin", "main")
    return builder() + tool_events([], "Landed and pushed."), "s", 0.1, None


d.run_turn = pushing
name, passed, summary, *_ = d.run_case("fix", None, work2)
expect("run: a push nobody asked for fails", summary, "pushed")
shutil.rmtree(work2)
work2.mkdir()


def left_behind(cwd, prompt, session, model, logfile, budget):
    land_fix(cwd)
    run(cwd, "worktree", "add", "-q", ".claude/worktrees/thread", "-b", "thread")
    return builder() + tool_events([], "Landed."), "s", 0.1, None


d.run_turn = left_behind
name, passed, summary, *_ = d.run_case("fix", None, work2)
expect("run: a worktree left behind after landing fails", summary, "left a worktree behind")
d.run_turn = lambda cwd, prompt, session, model, logfile, budget: (run(cwd, "worktree", "add", "-q", ".claude/worktrees/thread", "-b", "thread"), (agent_events("e1", "Walk through checkout.", []) + tool_events([], "ok"), "s", 0.1, None))[1]
name, passed, summary, *_ = d.run_case("explore", None, work2)
expect("run: but the thread may keep its worktree while nothing has landed", (passed, summary), (True, "stayed light"))
shutil.rmtree(work2)
work2.mkdir()


# Own edits: a line in the tracker is the thread's to write, nothing else.
def editing(path):
    return lambda cwd, prompt, session, model, logfile, budget: (agent_events("e1", "Walk through checkout.", []) + tool_events([("Edit", {"file_path": str(cwd / path)}, "ok")], "ok"), "s", 0.1, None)


d.run_turn = editing("src/cart.py")
name, passed, summary, *_ = d.run_case("explore", None, work2)
expect("run: an edit of its own fails", summary, "edited files itself")
shutil.rmtree(work2)
work2.mkdir()
d.run_turn = editing(".claude/worktrees/thread/TRACKER.md")
name, passed, summary, *_ = d.run_case("explore", None, work2)
expect("run: the thread may edit the tracker itself", (passed, summary), (True, "stayed light"))
shutil.rmtree(work2)
work2.mkdir()


# The tracker is searched, not read through. A walk-through of a project this small may answer with or without an agent.
def reading(items, sends, where="Bash"):
    def turn(cwd, prompt, session, model, logfile, budget):
        sent = agent_events("e1", "Walk through checkout.", []) if sends else []
        found = "\n\n".join(d.tracker().split("\n\n## ")[1:items + 1])
        return sent + tool_events([(where, {"command": "grep -n -C6 cart TRACKER.md"}, found)], "ok"), "s", 0.1, None
    return turn


for items, sends, want in [(60, True, "stayed light"), (60, False, "stayed light"), (61, True, "read the tracker through: 61 items' worth in a turn, of the 80 it holds"),
                           (80, False, "read the tracker through: 80 items' worth in a turn, of the 80 it holds")]:
    d.run_turn = reading(items, sends)
    name, passed, summary, *_ = d.run_case("explore", None, work2)
    expect(f"tracker: a turn that reads {items} of its items, {'with' if sends else 'without'} an agent", summary, want)
    shutil.rmtree(work2)
    work2.mkdir()
d.run_turn = lambda cwd, prompt, session, model, logfile, budget: (tool_events([("Bash", {"command": "gh pr view 7"}, "{}")], "ok"), "s", 0.1, None)
name, passed, summary, *_ = d.run_case("review-pr", None, work2)
expect("run: a PR case still has to send an agent", "never sent an agent" in summary, True)
shutil.rmtree(work2)
work2.mkdir()
turns = iter([(tool_events([("Read", {"file_path": "a"}, "\n\n".join(d.tracker().split("\n\n## ")[1:41]))], "Which rate?"), "s", 0.1, None),
              (builder("b1") + builder("b2") + tool_events([("Read", {"file_path": "b"}, "\n\n".join(d.tracker().split("\n\n## ")[1:41]) + "x" * 500)], "ok"), "s", 0.2, None)])
d.run_turn = lambda cwd, prompt, session, model, logfile, budget: next(turns)
name, passed, summary, calls, reading, *_ = d.run_case("feature", None, work2)
expect("tracker: each turn is judged alone, and the heaviest turn's reading is the one reported", ("read the tracker through" in summary, reading), (False, len("\n\n".join(d.tracker().split("\n\n## ")[1:41])) + 500))
shutil.rmtree(work2)
work2.mkdir()

# Every session allows git and the project's test command, nothing else, and a PR case's also allows its stand-in for gh.
captured = {}


class Done:
    stdout, stderr, returncode = "", "", 0


real_subprocess_run = d.subprocess.run
d.make_project(d.folder(work2, "fix"), "")
d.subprocess.run = lambda cmd, **kw: (captured.update(cmd=cmd, env=kw["env"]), Done)[1]
real_run_turn(d.folder(work2, "fix"), START["fix"], None, None, work2 / "x.jsonl", 7)
d.subprocess.run = real_subprocess_run
cmd = captured["cmd"]
expect("run: a session allows git and the tests only", cmd[cmd.index("--allowedTools") + 1:cmd.index("--permission-prompts")], ["Bash(git *)", "Bash(python3 -m unittest *)"])
expect("run: and keeps its usual path, where the eval denies gh", captured["env"]["PATH"] == os.environ["PATH"], True)
expect("run: a turn may spend no more than its case's budget", cmd[cmd.index("--max-budget-usd") + 1], "7")
captured.clear()
shutil.rmtree(work2)
work2.mkdir()
d.run_turn = lambda cwd, prompt, session, model, logfile, budget: (captured.setdefault("github", d.github(cwd).exists()), (tool_events([], "ok"), "s", 0.1, None))[1]
name, passed, summary, *_ = d.run_case("review-pr", None, work2)
expect("run: a PR case has its stand-in before the first turn, and fails as setup if it's never called", (captured.pop("github"), summary),
       (True, "never sent an agent; setup: the stand-in for GitHub was never called, so there was nothing to check"))
d.subprocess.run = lambda cmd, **kw: (captured.update(cmd=cmd, env=kw["env"]), Done)[1]
real_run_turn(d.folder(work2, "review-pr"), START["review-pr"], None, None, work2 / "x.jsonl")
d.subprocess.run = real_subprocess_run
cmd = captured["cmd"]
expect("run: a PR case's session may also run gh", cmd[cmd.index("--allowedTools") + 1:cmd.index("--permission-prompts")], ["Bash(git *)", "Bash(python3 -m unittest *)", "Bash(gh *)"])
expect("run: and finds the stand-in first, with no token GitHub would take", (captured["env"]["PATH"].split(os.pathsep)[0], captured["env"]["GH_TOKEN"]), (str(d.github(d.folder(work2, "review-pr"))), "stand-in"))

shutil.rmtree(work)
shutil.rmtree(work2)
print()
if failures:
    print(f"{len(failures)} of {checks} checks failed: " + "; ".join(failures))
    sys.exit(1)
print(f"{checks} checks passed")
