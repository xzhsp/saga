# Wiki Standards

This page brings the project wiki generation and maintenance requirements into the wiki itself as the standard for all future wiki updates.

## Purpose

Ensure that future contributors can find the maintenance rules, page conventions, and workflow directly inside the wiki even if they do not read the repository-root `AGENTS.md` first.

## Current Decision

The project wiki uses the Karpathy-style `persistent wiki` pattern:

- raw inputs and external references are the source of truth
- the wiki is the compiled persistent knowledge layer
- the LLM maintains the wiki over time instead of re-deriving everything from scratch on every task

## Bilingual Structure Standard

The wiki must maintain a mirrored bilingual structure:

- `docs/wiki/zh/`
- `docs/wiki/en/`

Both trees should maintain the same set of topic pages. Exact wording may differ, but meaning and scope must stay aligned.

The required pages currently include at least:

- `index.md`
- `log.md`
- `overview.md`
- `product-vision.md`
- `architecture.md`
- `system-components.md`
- `runtime-and-safety.md`
- `storage-model.md`
- `roadmap-mvp.md`
- `glossary.md`
- `wiki-standards.md`

## Maintenance Rules

1. Stable conclusions must be filed into the wiki.
2. Chat history is not a substitute for wiki updates.
3. Before substantial implementation work, check whether the wiki should be updated first.
4. The bilingual wiki must be updated when any of the following changes:
   - design conclusions
   - architecture boundaries
   - storage model
   - safety policy
   - MVP scope
5. For the changes above, the minimum required actions are:
   - update the relevant Chinese page
   - update the mirrored English page
   - append records to both `log.md` files
   - update both `index.md` files if the information architecture changes
6. Prefer updating existing pages instead of creating duplicate pages for the same concept.
7. If a concept becomes central and repeatedly referenced, promote it into its own page and add it to both indexes.
8. If a conclusion is still uncertain, label it clearly as an assumption, draft, or open question.
9. If a new conclusion supersedes an older one, update the older page explicitly instead of leaving silent contradictions in place.

## Page Conventions

All wiki pages should:

- use Markdown
- use short titles
- state the page purpose near the top
- prefer clear sections over long narrative sprawl
- use relative links to related pages
- distinguish current decisions, assumptions, risks, and open questions clearly

Recommended but optional section labels:

- `Purpose`
- `Current Decision`
- `Rationale`
- `Interfaces`
- `Risks`
- `Open Questions`
- `Next Updates`

## Index Rules

Each language tree's `index.md` is a content index, not a time log.

It must:

- list every maintained page
- provide a one-line summary for each page
- stay organized by topic instead of chronology
- act as the first navigation page for future agents entering the wiki

## Log Rules

Each language tree's `log.md` must remain append-only and should not rewrite historical events.

Each entry should use this heading shape:

`## [YYYY-MM-DD] <type> | <short subject>`

Suggested `type` values:

- `init`
- `design`
- `decision`
- `implementation`
- `refactor`
- `review`
- `lint`

Each entry should at minimum state:

- what changed
- which pages were updated
- why it matters

## Source Handling Rules

External references, discussion outcomes, and implementation findings may all feed into the wiki, but raw evidence and synthesized conclusions should remain distinguishable.

When a page is updated from a meaningful external reference, the update should:

- mention the source when appropriate in the page
- record the update in `log.md`

Speculative material that has not been accepted as a project decision should not be written as confirmed fact.

## Working Mode For Future Tasks

Future design, implementation, and review work should follow this order:

1. read `docs/wiki/README.md`
2. read the relevant language `index.md`
3. open the topic pages most relevant to the task
4. if the knowledge model changes, update the wiki before or alongside code changes

When asked a project question:

- answer from the wiki first when possible
- if the answer becomes a stable new conclusion, file it back into the wiki

When implementation reveals the wiki is stale or contradictory:

- do not work around the documentation
- update the wiki directly

## Relationship To AGENTS.md

`AGENTS.md` remains the repository-level schema entrypoint, while this page is the in-wiki standards page that can be cited directly.

If the two ever diverge, they should be reconciled so the project does not operate under two competing rule sets.
