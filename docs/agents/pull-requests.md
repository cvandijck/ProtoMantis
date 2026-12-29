# Pull requests

How agents write, check and follow up a pull request. `AGENTS.md` holds the rules every session needs up front: commits, opening the PR, and merging instead of rebasing.

## Description

Write the PR description in these sections, in this order. A PR is reviewed against its issue: the reviewer checks that the issue's Why is addressed and each of its Done when criteria is met.

- **Summary**: a sentence or two on how the change addresses the issue's Why: whether the problem or goal is resolved, not a list of code changes. End with `Closes #<issue>`.
- **Done when**: the issue's Done when criteria as a checklist. Tick each criterion that is met, with a short note on how: where in the code, or how it was checked (a test, CI, the UI in a browser with a screenshot). Leave a criterion that is not met unticked and say why.
- **Beyond the issue**: anything the PR does that the issue's What did not ask for, such as a refactor the change needed or a decision taken during the work. Leave the section out when there is nothing.

An issue written before this structure may call its done section "Acceptance criteria" or "Done when"; use it as the Done when.

### Without an issue

A small change, such as a docs fix, may skip the issue. Its Summary then gives the Why itself, and the PR lists its own short Done when criteria, ticked. The owner can still ask for an issue.

## Docs

Before opening the pull request, check each doc against the change and include any updates in the same PR. A doc change the issue needs is normally in its Done when already (see "Issue body" in `issue-tracker.md`); this check catches the rest. Each doc has one job:

| Doc | Update it when the change |
|---|---|
| `CHANGELOG.md` | is noticeable to users of the package or its console script. Record it under `## [Unreleased]`, in the matching heading (Added, Changed, Removed, Fixed, ...), written for those users, not about the code. Refactors, tests and CI need no entry. |
| `README.md` | adds, removes or renames a **capability**: a command or option, a supported file format, an install or run step, a public API its examples use, or a roadmap item. How an existing capability behaves (limits, defaults, output details) goes in the CHANGELOG only. Test: would someone deciding whether to use ProtoMantis, or looking for a feature, need this line? Run any changed code example. |
| `GLOSSARY.md` | introduces a domain term or changes what one means (see `domain.md`). |
| `docs/adr/` | makes a decision that is hard to reverse or that later work must follow (see `domain.md`). |
| `.claude/skills/protomantis/SKILL.md` | adds or moves a file or module that owns a concern. |

The PR description does not list which docs changed; the diff shows that.

When several pull requests for one milestone are made in parallel, and the owner agrees, each leaves `CHANGELOG.md` alone, so they do not conflict, and puts its entry in a "Changelog" section of its description. Once they are merged, a separate pull request adds all the entries under `## [Unreleased]`, before the release pull request.

## Review

- Comments that start with **Auto-review (Claude)** are the agent's own, posted under the owner's account by the `way-of-working:auto-review` skill, which also says how to read their replies, reactions and thread status. An **Unverified decision** comment and a **Refactor** comment wait for the owner; fixes of standards breaches are only counted in the review body.
- Act on a review only once it is submitted; comments in a pending review may still change. While the owner has a pending review on the PR, replies can't be posted either: agents post as the owner, and GitHub allows one pending review per user.
- Act on an owner's reply in a thread, or on a 👍 on one of these comments, which confirms its proposal: change the code, file the follow-up issue, explain, or leave it. A thread without either stays as it is, also when its comment arrives as a pull request event. So does a thread the owner resolved: the code is good as it is now.
- Answer every review comment in its own thread once it is handled: what was done, with the commit, or what was decided and why. A question gets its answer there too.
- A comment the owner decides in chat is closed there: record the decision in its thread, make the change it asks for, if any, and then resolve the thread. An answer to another question, or silence, is no decision.
- Leave every other review thread for the reviewer to resolve, your own included, once they have checked the change.
- Challenge review comments the way you would a spec or a design: when a request looks wrong, costly, or at odds with the code, an ADR or an earlier decision, say so in its thread with your reasoning and a recommended alternative, and wait for the owner's answer before acting on that comment. Handle the other comments meanwhile. When the disagreement needs more than one exchange, grill the owner on it (see "Grilling sessions" in `AGENTS.md`).
