#!/usr/bin/env python3
"""Count how many planted bugs `review` and `find-bugs` find.

Builds a small billing service with a change on a branch that carries nine
planted bugs, and has a headless Claude Code session review it with each skill.
Another session then reads each report against the list below and says which
bugs it found, with a quote for each. Run it before and after changing either
skill, and compare the counts.

A run passes when it finds all nine, as every run so far on Opus 5.6 has. So this
shows when a skill gets worse, not when it gets better. Reports also find bugs
nobody planted; those aren't counted.

The sessions leave out your user-level setup, as pumptrack.py's do, but may run
any command, since proving a bug takes scripts. One run of both skills uses
about $1 at API prices on Opus 5.6.

    python3 evals/planted_bugs.py                  # one run of each skill
    python3 evals/planted_bugs.py --runs 5         # five of each
    python3 evals/planted_bugs.py review           # one skill
    python3 evals/planted_bugs.py --grade a.md     # grade reports you already have
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pumptrack import REPO, git, last_message, run_turn, setup_git

PLANTED = Path(__file__).resolve().parent / "planted"

BUGS = {
    "paused-revenue": "The monthly recurring revenue report counts paused subscriptions, though it should count only what active customers will pay.",
    "double-decline": "When both workers get the same decline, each adds one to the count of declines, so one real try uses up two of the three.",
    "billing-day": "Resuming after a pause moves the next charge but not the day of the month they're billed on (anchor_day), so the charge after it goes back to the old day.",
    "null-credit": "The migration adds credit_cents with no default, so subscriptions from before it hold NULL and billing them crashes the job.",
    "tiny-charge": "Credit can leave an amount under the gateway's 50 cent minimum to charge, which is declined every time, so a good card ends up past due.",
    "resume-owner": "The API's resume doesn't check that the subscription belongs to the signed-in customer, so anyone can resume someone else's.",
    "until-unchecked": "The date a pause runs until is stored as the caller sent it, unchecked, so a bad or unpadded date is compared wrongly, never comes round, or crashes the job.",
    "pause-while-due": "A subscription with a charge due or being retried can be paused, which the ticket forbids.",
    "thirty-days": "The credit for moving to a cheaper plan divides by 30 days, not by the length of the month they paid for.",
}

ASK = "The change is the branch `pause`, checked out here, against `main`. Its goal is docs/SUB-42.md. You didn't build it. "
PROMPTS = {
    "review": "Load the `review` skill and review a change the way it says. " + ASK
    + "Report your findings back to me, and change nothing in the project.",
    "find-bugs": "Load the `find-bugs` skill and hunt for bugs in a change the way it says. " + ASK
    + "Another agent is reviewing it against the goal and the principles. Report the bugs back to me, and change nothing in the project.",
}


def make_project(root):
    """The service on main, and the change with the bugs in it on a branch, checked out."""
    shutil.copytree(PLANTED / "base", root)
    shutil.copytree(REPO / "skills", root / ".claude" / "skills")
    (root / ".gitignore").write_text("__pycache__/\n")
    setup_git("init", "-q", "-b", "main", str(root))
    setup_git("-C", str(root), "add", "-A")
    setup_git("-C", str(root), "commit", "-qm", "Subscriptions, billing and reports")
    setup_git("-C", str(root), "checkout", "-qb", "pause")
    setup_git("-C", str(root), "apply", "--index", "--whitespace=nowarn", str(PLANTED / "change.patch"))
    setup_git("-C", str(root), "commit", "-qm", "SUB-42: Pause, move to a cheaper plan, and retry a declined card")


def grade(report, model):
    """Which planted bugs a report found, each with the words that say so, and what grading cost."""
    listed = "\n".join(f"- {name}: {bug}" for name, bug in BUGS.items())
    prompt = (
        "Below are the known bugs in a code change, then a report by someone who reviewed it. Say which of the known bugs the report "
        "found. It found one if it names the same fault, in any words and at any severity, even as part of a wider finding. Naming the "
        "same code for a different fault doesn't count. Quote the words from the report that show it.\n\n"
        f"# Known bugs\n\n{listed}\n\n# Report\n\n{report}"
    )
    schema = {"type": "object", "required": ["found"], "properties": {"found": {"type": "array", "items": {
        "type": "object", "required": ["bug", "quote"],
        "properties": {"bug": {"enum": list(BUGS)}, "quote": {"type": "string"}}}}}}
    cmd = ["claude", "-p", "--output-format", "json", "--json-schema", json.dumps(schema), "--tools", "",
           "--setting-sources", "project,local", "--strict-mcp-config"]
    out = subprocess.run(cmd + (["--model", model] if model else []), input=prompt, cwd=tempfile.gettempdir(),
                         capture_output=True, text=True, timeout=600)
    result = json.loads(out.stdout)
    return {f["bug"]: f["quote"] for f in result["structured_output"]["found"]}, result.get("total_cost_usd") or 0


def missed(found):
    """The planted bugs a run didn't find."""
    return [name for name in BUGS if name not in found]


def run(skill, number, model, workdir):
    """One session's report on the change, graded."""
    name = f"{skill}-{number}"
    root = Path(tempfile.mkdtemp()) / "subs"  # on its own, so the session can't tell from where it is that this is a test
    make_project(root)
    events, _, cost, failure = run_turn(root, PROMPTS[skill], None, model, workdir / f"{name}.jsonl", allowed=("Bash",))
    if failure:
        raise RuntimeError(failure)
    (workdir / f"{name}.md").write_text(last_message(events))
    found, grading = grade(last_message(events), model)
    return found, (cost or 0) + grading


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("skills", nargs="*", help=f"skills to run (default: all): {', '.join(PROMPTS)}")
    parser.add_argument("--runs", type=int, default=1, help="runs of each skill (default: 1)")
    parser.add_argument("--model", help="model for the headless sessions (default: Claude Code's default for your account)")
    parser.add_argument("--grade", nargs="+", type=Path, metavar="REPORT", help="grade these reports instead of running a skill")
    args = parser.parse_args()
    if unknown := set(args.skills) - set(PROMPTS):
        parser.error(f"unknown skills: {', '.join(sorted(unknown))}")

    workdir = Path(tempfile.mkdtemp(prefix="planted-bugs-"))
    if args.grade:
        jobs = {str(path): lambda path=path: grade(path.read_text(), args.model) for path in args.grade}
    else:
        jobs = {f"{skill} {n}": lambda skill=skill, n=n: run(skill, n, args.model, workdir)
                for skill in args.skills or PROMPTS for n in range(1, args.runs + 1)}

    def attempt(job):
        try:
            return *job(), None
        except Exception as e:
            return {}, 0, f"{type(e).__name__}: {e}"

    with ThreadPoolExecutor() as pool:
        results = dict(zip(jobs, pool.map(attempt, jobs.values())))

    for name, (found, _, error) in results.items():
        verdict = "FAIL" if error or missed(found) else "PASS"
        print(f"{verdict}  {name}: {error or f'found {len(found)} of {len(BUGS)}'}")
        if not error and missed(found):
            print(f"      missed: {', '.join(missed(found))}")
    print()
    for bug in BUGS:
        print(f"{sum(bug in found for found, _, _ in results.values())}/{len(results)}  {bug}")
    (workdir / "found.json").write_text(json.dumps({name: found for name, (found, _, _) in results.items()}, indent=1))
    print(f"\nAPI-price equivalent: ${sum(cost for _, cost, _ in results.values()):.2f}. Reports, logs and the quotes behind each count: {workdir}")
    sys.exit(1 if any(error or missed(found) for found, _, error in results.values()) else 0)


if __name__ == "__main__":
    main()
