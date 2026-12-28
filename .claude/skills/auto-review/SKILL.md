---
name: auto-review
description: Review a pull request against the standards and its issue, and for a refactor it calls for; fix standards breaches and ask the owner about the decisions that need them.
disable-model-invocation: true
---

# Auto-review

Run it right after opening a pull request, or when the owner asks for it on an existing one. It fixes what breaks a standard, says when the change calls for a refactor, and asks the owner only about the decisions that need them. The owner's attention is the scarce part: a thread that ends in "keep it" cost more than it gave.

## 1. Gather

- The diff and its commits: `git diff origin/<base>...HEAD` and `git log origin/<base>..HEAD`.
- The spec: the issue the pull request closes, with its comments (Why, What, Done when, Out of scope). Without an issue, the pull request's Summary and Done when.
- The standards: `CODING_STANDARDS.md`, and the ADRs in `docs/adr/` the diff touches.

## 2. Run the three passes

Fit the review to the change. For a small or simple one, do the passes yourself; for a larger one, start three subagents in the same turn, so no pass sees another's findings. Give each the diff command, the commit list and only its own sources, and ask for its findings as path, line, finding and proposal.

**Standards pass**, with the standards files: apply every rule to every hunk. A finding names the rule (file and heading) and the line that breaks it. Leave out what Ruff enforces. Hold every added or changed test against "Tests" in `CODING_STANDARDS.md`, and look as hard for tests to delete or merge as for missing ones. Done when every rule has been applied to every hunk.

**Unverified decisions pass**, with the spec: find the **unverified decisions**, those in the diff that the spec does not dictate, made while implementing and never confirmed by the owner. Look at:

- names, types, modules and state fields the spec does not name;
- where code lives, and what it reuses or duplicates;
- data formats, defaults, limits and error behavior;
- cases the spec does not mention and the code handles one way;
- dependencies, and refactors beyond what the spec needs.

For each, say what was chosen, the main alternative, and why this one. Check whether the decision matches how the rest of the code handles the same kind of thing; when it doesn't, propose the consistent option, even against an earlier decision (see "Consistency" in `CODING_STANDARDS.md`). A decision the spec's What already settles is not a finding, unless it is inconsistent with the rest of the code. Done when every added or changed function, class and file has been checked for decisions.

Then sort the decisions. One **needs the owner** when at least one holds:

- a user would notice it, and the spec does not settle it;
- it is costly to undo: a public API, a file format, a dependency, or where shared code lives and what it is called;
- it made the change larger or more complex than the request suggests (see "Challenge before complex changes" in `AGENTS.md`);
- you doubt it, or would do it differently on second thought. When the better option is clear, make the change instead of asking.

The others, such as internal mechanics and private names, are yours to decide.

A decision the user would notice gets a thread even when you are confident in it; the review body is for what only a reader of the code would notice.

**Refactor pass**, with the diff and the whole of each class and module it changes, their callers included: decide whether the change warrants a refactor now. It does when the new code exposes complexity that another structure or pattern would remove. Look for:

- a class that took on a second job, or state that several classes now keep in step;
- parts that report back through callbacks, or pass along what they don't use themselves;
- the same condition, sequence or special case repeated where the new code meets the old;
- an existing structure the new code had to work around.

A finding names the complexity and where it shows, the structure or pattern that removes it, what gets simpler, and the size of the refactor. Code that would only look tidier, or a structure for a need that may come later, is not a finding. Most changes warrant no refactor. Done when every class and module the diff changes has been judged as it now stands, not only its changed lines.

Then place each refactor:

- **In this pull request, without asking**: it is small, stays within the code the pull request already changes, and touches no public API or file format.
- **Ask the owner**: every other one. Recommend doing it in this pull request when merging without it would leave a structure the next change builds on, and a follow-up issue when it is large enough to bury the change under review, or reaches code the change does not touch.

## 3. Fix and refactor

Fix every Standards finding, run `make pre-commit` and the tests, commit as `fix: follow <rule> (auto-review)` or under the type the fix fits. Then make each refactor that needs no asking, in a commit of its own of type `refactor`, with the behavior unchanged and the tests passing, and add it to "Beyond the issue" in the pull request's description. Push.

## 4. Post

Post one review with event `COMMENT` on the new head commit. Each decision and each refactor that needs the owner gets an inline comment, so the owner can answer it in its own thread. Everything else goes in the review body, briefly. With neither, post the body alone.

```bash
gh api repos/{owner}/{repo}/pulls/<number>/reviews -X POST --input review.json
```

with `review.json` holding `commit_id` (the head commit), `event`, `body` and `comments` (`path`, `line`, `side`, `body`).

- Put each comment on the line it is about: `side: "RIGHT"` for an added or unchanged line, `side: "LEFT"` for a deleted one.
- A finding about no line in the diff, such as a convention question, goes on the changed line it is most closely about: the line that makes the decision or shows the complexity, or else the first changed line of the most relevant file. Its comment says which wider question it raises.
- An unverified decision's comment starts with **Auto-review (Claude) · Unverified decision**, then the finding, then a question or a proposal for the owner.
- A refactor's comment starts with **Auto-review (Claude) · Refactor**, then the finding, then your recommendation: in this pull request or as a follow-up issue, and why.
- The review body starts with **Auto-review (Claude)**. It gives the number of Standards fixes with their commit, one line for each refactor made, with its commit, or that none is warranted, and one line for each other decision a reviewer may wonder about. With no findings, it says so.
- End the review body and every comment with the Claude Code footer.

## 5. Follow up

When the owner says they responded, read all three for every thread:

- replies: `gh api repos/{owner}/{repo}/pulls/<number>/comments`;
- 👍 reactions: `gh api repos/{owner}/{repo}/pulls/comments/<id>/reactions`;
- resolved state: `gh api repos/{owner}/{repo}/pulls/<number>/ccr/review_threads`.

Handle them as "Review" in `docs/agents/pull-requests.md` says.

When the owner decides a comment in chat instead, reply in its thread with what was decided and why, push the change it asks for, if any, and resolve the thread: `gh api -X POST repos/<owner>/<repo>/pulls/<number>/ccr/comments/<id>/resolve`, with `<id>` the thread's first comment and every value written out, one call per thread.

When the owner agrees to a follow-up issue for a refactor, file it without grilling: type `chore`, status `needs-refinement`, with the finding as its Why and links to the pull request and the thread. Answer the thread with its number.
