# Issue tracker: GitHub

Issues and specs for this repo live in GitHub Issues. Use the `gh` CLI.

## Conventions

In cloud sessions only `gh api` works; `gh issue` and `gh pr` are refused. Use the REST endpoints there, such as `gh api repos/{owner}/{repo}/issues/<number>` to read and `gh api repos/{owner}/{repo}/issues/<number>/comments -f body=...` to comment.

- Create: `gh issue create --title "..." --body "..."`
- Read: `gh issue view <number> --json number,title,body,labels,comments`
- List: `gh issue list --state open`
- Comment: `gh issue comment <number> --body "..."`
- Apply or remove labels: `gh issue edit <number> --add-label "..."` or `--remove-label "..."`
- Close: explain the resolution in a comment, then run `gh issue close <number>`.
- Use GitHub issue dependencies for blockers when available; otherwise add `Blocked by: #<n>` to the issue body.
- Infer the repo from the Git remote. Before the first issue creation in a session, confirm the target with `gh repo view --json nameWithOwner`. File issues only in the user's own repo.

## Labels

Every issue gets one type and one status. Priority and milestone are optional and separate from the status.

- Type: `bug`, `enhancement` (feature), `chore` (maintenance, refactoring, tooling), `documentation`.
- Status, which says whether the issue can be implemented:
  - `needs-refinement`: the spec is not settled. Every new issue starts here.
  - `ready`: the spec is settled. It can be implemented without more grilling.
  - `blocked`: settled, but waiting on another issue or a decision; say which in the body.
- Priority, which says how important the issue is, not when it is done:
  - `priority:high`: core to ProtoMantis or its users; without it something important is missing or broken.
  - `priority:medium`: a clear improvement that users or development will notice.
  - `priority:low`: nice to have, polish, or a small or uncertain gain.
- Milestone: the release the issue is planned for. No milestone means backlog, not planned.
- `wayfinder:map` marks a map issue (see Wayfinding).
- `on-hold` marks a draft pull request the owner set aside, with its work kept on the branch. Its comment says why and what is left. Its issue leaves its milestone. To pick it up again, remove the label.


## Issue body

Every issue, whatever its type, uses these sections in this order. The type label says what kind of issue it is; the body does not repeat it. There are no issue forms: write the body with `gh issue create --body`.

- **Why**: the problem or goal, and who it matters to.
- **Steps to reproduce** (bugs only): the steps, what happened and what was expected.
- **What**: the change, written as the decisions that refinement settled.
- **Done when**: checkable criteria. Include the doc updates the change needs (see "Docs" in `pull-requests.md`), such as "README lists the truncate operation" or "CHANGELOG entry under Added". The pull request answers these criteria one by one.
- **Out of scope**: what was explicitly left out, so it is not reopened during implementation.
- **Links**: `Blocked by: #<n>`, `Part of #<map>`, related issues and ADRs.

Which sections an issue needs depends on its status:

- `needs-refinement`: Why, and for a bug Steps to reproduce, as far as known.
- `ready`: Why, What and Done when.

Leave a section out when it has nothing to say; don't write "None". An issue written before this structure keeps its old headings until it is next refined or picked up; its "Acceptance criteria" or "Done when" counts as the Done when.

## Status changes

- Refinement settles the spec: the agent sets `ready` itself. It ends with a suggested priority and milestone, each with its reasoning, and applies them only once the owner agrees.
- "Park it" or "don't refine it now": file or keep it as `needs-refinement`, with what the owner gave.
- "It needs no refinement" or "mark it ready": set `ready` without grilling. First check that the body has a Done when section, and write it from the body if it is missing.
- When it is unclear which of these the owner means, ask.

The labels and milestones are the backlog; there is no project board. Backlog views:

- Next up: `gh issue list --label ready --milestone <current milestone>`
- Important: `gh issue list --label priority:high`
- To refine: `gh issue list --label needs-refinement`

## Pull requests as a triage surface

**PRs as a request surface: no.**

## When a skill says "publish to the issue tracker"

Create a GitHub issue.

## When a skill says "fetch the relevant ticket"

Read it with `gh issue view`.

## Wayfinding

Use one issue labelled `wayfinder:map` as the map, with child issues for tickets. Link children as sub-issues when available; otherwise use `Part of #<map>` in the body. Claim work by assigning the issue, and record the resolution before closing it.
