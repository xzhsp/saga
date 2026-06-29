# Project Wiki Schema

This repository uses an LLM-maintained project wiki as the primary design memory and planning surface.

The wiki follows the "persistent wiki" pattern:

- Raw inputs and external references are the source of truth.
- The wiki is the compiled knowledge layer.
- This `AGENTS.md` file is the schema that defines how the wiki must be maintained.

## Purpose

The project is building a resident desktop agent for macOS focused on content assembly and web publishing:

- users provide an article, title, or source link through a lightweight app surface
- the agent analyzes, rewrites, enriches, and assembles a publish-ready content package
- the agent then operates web-based publishing flows under controlled safety constraints
- the system emphasizes safety, replayability, and controlled execution

The wiki is not optional documentation. It is the persistent artifact that future design, implementation, and review work must follow.

## Canonical Documentation Layout

The wiki lives under `docs/wiki/` and is mirrored in two languages:

- `docs/wiki/zh/` for Simplified Chinese
- `docs/wiki/en/` for English

Both trees must maintain the same topic structure.

Current required pages:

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
- `content-pipeline.md`
- `content-package.md`
- `media-assets.md`
- `wechat-publishing-workflow.md`
- `publishing-safety.md`
- `wiki-standards.md`

`docs/wiki/README.md` is the entry page for human readers and should link to both language trees.

## Maintenance Rules

1. Stable conclusions belong in the wiki.
2. Chat history is not a substitute for wiki updates.
3. Before substantial implementation, check whether the wiki needs to be updated first.
4. After any important design decision, architecture change, storage change, safety-policy change, or MVP scope change:
   - update the relevant wiki page in `zh`
   - update the mirrored wiki page in `en`
   - append a brief entry to both `log.md` files
   - update both `index.md` files if pages are added, renamed, or materially reframed
5. Keep Chinese and English pages semantically aligned. Exact sentence-by-sentence translation is not required, but meaning and scope must match.
6. Prefer editing existing pages over creating duplicate pages for the same concept.
7. If a new concept becomes central and is repeatedly referenced, promote it into its own page and link it from both indexes.
8. If a claim is uncertain, label it clearly as a draft, assumption, or open question.
9. If a newer decision supersedes an older one, update the old page and note the change instead of letting contradictions accumulate silently.

## Page Conventions

All wiki pages should:

- use Markdown
- have a short title
- start with a concise purpose statement
- prefer clear sections over narrative sprawl
- link related pages using relative markdown links
- distinguish between current decisions, assumptions, and open questions

Recommended section labels when useful:

- `Purpose`
- `Current Decision`
- `Rationale`
- `Interfaces`
- `Risks`
- `Open Questions`
- `Next Updates`

## Index Rules

`index.md` is the content map for each language tree.

It must:

- list every maintained page
- give a one-line summary for each page
- stay organized by topic, not chronology
- act as the first stop for future agents before they drill into individual pages

## Log Rules

`log.md` is append-only and chronological.

Each entry should start with this shape:

`## [YYYY-MM-DD] <type> | <short subject>`

Suggested types:

- `init`
- `design`
- `decision`
- `implementation`
- `refactor`
- `review`
- `lint`

Each entry should briefly state:

- what changed
- which pages were updated
- why the change matters

## Source Handling

External references, notes from conversations, and implementation findings can influence the wiki, but raw evidence should remain distinguishable from synthesized conclusions.

When a page is updated from a meaningful external reference:

- mention the reference in the page when appropriate
- record the update in `log.md`

Do not treat speculative chat output as a confirmed fact unless it has been accepted as a design decision.

## Working Mode For Future Sessions

When asked to design, extend, or implement this project:

1. read `docs/wiki/README.md`
2. read the relevant language `index.md`
3. open the most relevant topic pages
4. update the wiki before or alongside any major code change if the knowledge model changed

When asked a project question:

- prefer answering from the wiki if the answer is already there
- if the answer is newly established, file it back into the wiki

When implementation begins:

- plans should align with the current wiki
- if implementation discovers a contradiction, update the wiki instead of working around stale documentation

## Initial Scope Baseline

Until superseded by the wiki itself, the baseline product direction is:

- platform: macOS
- product form: resident desktop agent app
- initial domain: content assembly and WeChat Official Account web publishing
- framework learning target: DeerFlow 2 as an orchestration layer, not the entire product framework
- initial publishing target: generate a draft and land it on the WeChat web editor page
- final publish step: always requires explicit human confirmation
- image support baseline: user-supplied images, extracted article images, and template-based cover generation
- core product priorities: safety, controlled runtime, observability, replay, and incremental MVP delivery
