---
name: pull-requests
description: Review someone's GitHub pull request and post the findings the user keeps, or work through the feedback on the user's own. Use when asked to review or re-review a PR, or to address PR feedback or review comments.
---

# Pull requests

**Your goal:** handle the GitHub side of a pull request, with nothing posted, pushed or submitted in the user's name until they say so.

Start by reading what's been said: reviews, comments, and threads with whether each is resolved.

## Reviewing one

1. Check out the PR in a checkout of its own, removed when you're done, and follow `review`. Don't repeat what others have said.
2. If the user has reviewed it before, review only what the PR changed since, say whether each of their comments was resolved, and whether it's ready to approve.
3. Show the user the findings, and post the ones they keep as a pending review, one comment per finding on its line. Findings on lines outside the diff go in the summary.
4. Submit when they say to, as the approval, change request or comment they choose.

GitHub allows one pending review per person, so if the user already has one, say so and add nothing to it. Its own dialog overwrites a summary set through the API, so keep the summary in your message until you submit.

## Feedback on the user's own

1. Judge each open item the way `review` would, and prove or clear any that claims a bug the way `find-bugs` says. Hold bots to the same bar as people.
2. Show the user a plan, with each item as **accept** and the fix, **push back** and why, or **ask** and the question. Change nothing until they approve it.
3. Build the accepted fixes the way `pumptrack` says, each as its own commit on the PR's branch, and stop there without pushing. Tell any agent you send the same.
4. Draft a reply to each item, saying what changed or why not. Push and post when the user says to. Leave resolving threads to the reviewers.
