# ADR 0001: Record architecture decisions

- **Status:** Accepted
- **Date:** 2026-12-28
- **Deciders:** ProtoMantis developers
- **References:** `docs/agents/domain.md`, `AGENTS.md`

## Context

Decisions that shape the code, such as a package boundary, a file format or a dependency, get made in issues, pull requests and conversations, and are then lost. A later contributor, person or agent, sees the code but not why it is that way, and may undo the decision without knowing it was one.

## Decision

- Record each decision that is hard to reverse, or that later work must follow, as an ADR in `docs/adr/`, numbered `NNNN-short-title.md`, in the sections of this file: a header (status, date, deciders, references), Context, Decision, Consequences and Alternatives considered.
- An ADR holds until a new ADR replaces or amends it. The old ADR stays, with its status saying which ADR replaced or amended it and how.
- A change that contradicts an ADR says so explicitly, and comes with the new or amended ADR.

## Consequences

- Reviews check code against the ADRs as well as `CODING_STANDARDS.md`.
- Small, easily reversed choices stay out of `docs/adr/`; the pull request that makes them records them.

## Alternatives considered

| Alternative | Why not |
| --- | --- |
| Decisions only in issues and pull requests | Hard to find later, and nothing says which decision still holds. |
| One design document | Grows stale as a whole; ADRs are dated and replaced one at a time. |
