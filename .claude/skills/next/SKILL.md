---
name: next
description: Pick this session's work from the open pull requests and the issue backlog.
disable-model-invocation: true
---

# Next

Recommend one piece of work for this session. The owner picks; start it once they have.

Use `gh api` for every read: it works in local and cloud sessions. `{owner}/{repo}` fills in from the Git remote.

## 1. Read the state

- Open pull requests: `repos/{owner}/{repo}/pulls?state=open`. For each, its labels, its `mergeable_state`, the check runs of its head commit, its reviews and its review comments.
- Open issues: `repos/{owner}/{repo}/issues?state=open&per_page=100`, leaving out pull requests. Note each one's status label (`ready`, `needs-refinement`, `blocked`), priority and milestone.
- Open milestones: `repos/{owner}/{repo}/milestones`, with each one's count of open issues, and the release tags: `repos/{owner}/{repo}/tags`. A milestone is released once a `v<milestone>` tag exists.
- Each open Dependabot pull request (author `dependabot[bot]`): its impact on the repository. Read which packages move and between which versions (its body and changed files). Then read their release notes or changelog across that range, where the network allows. Look for breaking changes, deprecations and changed defaults, and check them against where the repository uses each package (`grep` the code, `pyproject.toml`, the Dockerfile and the workflows). Add the check runs of its head commit. A concern is something that could break or change the package, the build, CI or the Docker image, with its evidence. A major version bump with no release notes to read is also a concern.

A comment that starts with **Auto-review (Claude)** or ends with the Claude Code footer is the agent's, although it is posted under the owner's account. Every other comment is the owner's.

Done when every open pull request is sorted as *on hold*, *needs work*, *waiting on the owner* or *ready to merge*, every Dependabot pull request has its concerns or none, every open issue has its status, priority and milestone, and every open milestone is known as released or not.

## 2. Pick

Take the first rule that gives a candidate:

1. A pull request that needs work: failing checks, a merge conflict, or an owner comment with no answer after it.
2. The earliest open milestone, when it has no open issues left and no release tag: release it, following "Releasing" in `docs/releasing.md`. The session prepares the release pull request; the owner merges it and pushes the tag, and the milestone is closed once the **Release** workflow has succeeded. A finished milestone that already has its tag only needs closing. A finished milestone is released before the next one's work starts.
3. No open milestone: plan the next one, following "Plan a milestone" below. The owner decides what comes next before any backlog issue is started.
4. A `ready` issue in the earliest open milestone: the milestone is what the owner decided to do next, priority included. Rank by `priority:high`, then `priority:medium`, then `priority:low`, then no priority.
5. With nothing `ready` in that milestone: its `needs-refinement` issue that rule 4's ranking puts first, to refine with the owner. Refining the next milestone comes before implementing a later one; the owner can still choose to implement first.
6. A `ready` issue in a later milestone, earliest milestone first and ranked as in rule 4, then one without a milestone.
7. The `needs-refinement` issue rule 6 would rank first.

A pull request labelled `on-hold` is set aside: it is never a candidate, whatever its checks, conflicts or comments. A merge conflict counts as needs work on any other pull request, also on one that waits on the owner. Without one, a pull request waiting on the owner's review or merge is the owner's work, not the session's.

## 3. Answer

- **Recommended:** the item, one sentence on why, and its opening line, such as "Implement #222", "Refine #213", "Release 0.9.0", "Plan milestone 0.13.0" or "Address the review on #227". For a milestone to plan, include the proposal.
- **Alternatives:** the next two candidates, each with its opening line.
- **Waiting on you:** pull requests to review or merge.
- **On hold:** each `on-hold` pull request, in one line.
- **Dependency updates:** each open Dependabot pull request with its concerns and their evidence, or, with no concern, a suggestion to merge it.

Then wait for the owner's pick.

## Plan a milestone

Propose one milestone from the backlog:

- **Theme:** what the release is about, in one sentence. Build it around the issue that rule 4's ranking puts first among the `ready` ones, or among the `needs-refinement` ones when none is `ready`.
- **Issues:** that issue, the ones it unblocks or that share its theme, and small independent ones that can drop out. Give each its status, priority and reason, and list them in working order, blockers first.
- **Left out:** the issues the owner might expect in it, each with the reason.
- **Version:** from "Choosing the next version" in `docs/releasing.md`, applied to those issues.

Once the owner agrees, create the milestone with the theme as its description, and add the issues to it. Then pick again from step 2.
