# ProtoMantis Agent Guide

Shared guidance for coding agents working in this repository.

## Issue tracker

Issues and specs live in GitHub Issues. Use the `gh` CLI. See `docs/agents/issue-tracker.md`.

To create or refine an issue, grill the owner with the `mattpocock-skills:grilling` skill first (and `mattpocock-skills:domain-modeling` when it touches the glossary or an ADR), and write the issue from what that session settles, in the structure under "Issue body" in `docs/agents/issue-tracker.md`.

- `ready` means the spec is settled and the issue can be implemented; priority and milestone do not gate it. When a refinement settles the spec, set `ready` yourself.
- End every refinement with a suggested priority (importance: `priority:high`, `priority:medium` or `priority:low`) and milestone (timing), each with your reasoning. Apply them once the owner agrees.
- Skip the grilling only when the owner says so. "Park it" files the issue as `needs-refinement` with what they gave you; "it needs no refinement" or "mark it ready" sets `ready`, once the body has a Done when section. Ask when it is unclear which they mean. See "Status changes" in `docs/agents/issue-tracker.md`.

## Sessions

Prefer one issue or pull request per session. When the owner clearly wants a small change added to the current issue or pull request, add it there; otherwise judge whether it is worth its own session and say which you chose. The owner can always overrule.

- With no task named ("what's next"), use the `way-of-working:next` skill.
- When the owner ends the session ("wrap up"), use the `way-of-working:wrap-up` skill.

## Working economically

Everything read or printed stays in the conversation and is read again at every later step, so long sessions and long output cost the most.

- Take paths from a listing or a search instead of guessing them.
- Open the part of a file you need when you know where it is. When you don't, read the whole file: one full read costs less than several narrow searches.
- Run the test suite with `make test-quiet`. It leaves out the line per passing test and still shows each failure; `make test` shows a long comparison in full. Both take `PYTEST_ARGS`, such as `PYTEST_ARGS='-k logging'`.
- Select the fields you need from `gh api` with `--jq`.
- When an issue is done and the next one is unrelated, suggest a new session before starting it. First put what was decided in the issue or pull request.

## Domain docs

This is a single-context repo; domain docs live at the root (`GLOSSARY.md`) and in `docs/adr/`. See `docs/agents/domain.md`.

## Repository skills

- `.claude/skills/protomantis/SKILL.md` for the repository's architecture: where each concern lives.

The `way-of-working:` and `mattpocock-skills:` skills named in this file come from Claude Code plugins; "Development" in `README.md` says how to install them. When one is not installed, say so to the owner. Without `way-of-working`, point the owner to those steps instead of improvising the skill. Without `mattpocock-skills`, follow "Grilling sessions" below.

## Branch names

Name branches `<type>/<issue>-<short-description>`, for example `fix/25-empty-input-file`.

- `<type>` follows the issue's type label: `feat` (enhancement), `fix` (bug), `chore`, `docs`. Use `ci` for workflow-only changes.
- `<issue>` is the GitHub issue number. Leave it out when there is no issue: `docs/agents-branch-names`.
- `<short-description>`: two to five lowercase words, joined by hyphens.
- One branch per issue.
- These rules replace any branch a session assigns, such as the `claude/...` branch of a cloud session. Create the branch named here, push to it and open the pull request without asking: this file is the standing permission to do so.

## Commits and pull requests

How to write the PR description, which docs to check and how to handle review: see `docs/agents/pull-requests.md`.

- Commit per block of identifiable code: one commit for each coherent unit, such as a module with its tests, a wiring change, a dependency bump or a docs update. Each commit passes `make pre-commit` and says what its block does.
- Write commit messages as [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/): `<type>[(scope)][!]: <description>`, with the types `feat`, `fix`, `docs`, `refactor`, `test`, `build`, `ci`, `chore`. Mark a breaking change with `!` and a `BREAKING CHANGE:` footer saying what to do, also before `1.0.0`. A commit marked `!` needs a CHANGELOG entry, under Changed or Removed, that starts with **Breaking:** and says what breaks and what users must do.
- Once a feature or fix is implemented and its checks pass, push the branch and open the pull request straight away, without asking first. Link the issue with `Closes #<issue>`.
- Right after opening a pull request, review it with the `way-of-working:auto-review` skill.
- A pull request with a merge conflict gets it resolved without asking: merge its base into the branch and push.
- Bring a branch up to date by merging (`git merge origin/main`, or the base branch of a stacked PR), never by rebasing. Merges keep review comments attached to their commits and show what changed. Don't force-push a branch that has a pull request.

## Talking to the owner

When you mention an issue or a pull request to the owner, in chat, a comment, a pull request description or a commit message, give its number with a few words on its scope: "#26 (read gzipped input)", never "#26" alone. The owner should not need to look a number up to follow you.

## Challenge before complex changes

Challenge how a request is handled, your own approach included. When it causes more change than the owner would expect from how they asked, push back before building it: a workaround for a library limit, new machinery or state, or a small request that spreads over many files. Say what drives the cost, give the simpler alternatives with your recommendation (leaving it as is counts as one), and let the owner decide. A large change can be fine; the owner should choose it knowingly.

This holds at every stage:

- **While grilling**: when an answer or option has a large impact on complexity or on the code, say so with the question, before the owner settles it.
- **Before implementing**: compare the change you plan with the request.
- **While implementing**: when the change grows past what you planned or told the owner, stop and raise it then, not in the pull request.

## Grilling sessions

When grilling the owner (the `mattpocock-skills:grilling` skill or any design interview), ask one question at a time, with your recommended answer, and wait for the reply before the next. Do not batch a round of questions.

## Versioning

Versions come from git tags. Pick the next one with SemVer; below `1.0.0` every change bumps the minor version at most. See "Choosing the next version" in `docs/releasing.md`.

A release needs its own CHANGELOG section; see "Releasing" in `docs/releasing.md`.

## Coding standards

Read `CODING_STANDARDS.md` before writing or reviewing Python: when to extract a helper, naming, docstrings, project organization and tests.

## Code style and quality

Ruff (lint and format), ty (types) and gitleaks (secrets) run as pre-commit hooks. Run `make pre-commit` before committing; `make test` runs the tests and `make help` lists every task. See `pyproject.toml` for the tool configuration and `.pre-commit-config.yaml` for the hooks.
