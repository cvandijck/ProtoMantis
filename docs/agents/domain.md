# Domain Docs

How engineering skills should consume this repo's domain documentation.

## Before exploring

- Read the root `GLOSSARY.md` if it exists.
- Read `docs/adr/` decisions relevant to the area.
- If either is absent, proceed silently; domain-modeling creates these when useful.

## Layout

This is a single-context repo. The glossary belongs at the root and ADRs belong in `docs/adr/`.

## Use the glossary's vocabulary

Use domain terms as defined in `GLOSSARY.md`. If a needed concept is missing, note the gap for domain-modeling.

Change an existing glossary entry only when its domain meaning changes. A new implementation, such as how a term is stored in code, is no reason to reword a definition.

## Write an ADR

Write an ADR for a decision that is hard to reverse or that later work must follow, in the sections of `docs/adr/0001-record-architecture-decisions.md`, numbered after the last one. Small, easily reversed choices stay in their pull request.

## Flag ADR conflicts

If a proposed change contradicts an existing ADR, call out the conflict explicitly rather than silently overriding it.
