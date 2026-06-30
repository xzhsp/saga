# Project Wiki Log

This log is the append-only timeline for the English wiki.

## [2026-06-29] init | establish the bilingual project wiki baseline

Created the initial project wiki structure and defined it as the persistent knowledge layer for future design and implementation work.

Updated pages:

- `docs/wiki/README.md`
- `docs/wiki/en/index.md`
- `docs/wiki/en/overview.md`
- `docs/wiki/en/product-vision.md`
- `docs/wiki/en/architecture.md`
- `docs/wiki/en/system-components.md`
- `docs/wiki/en/runtime-and-safety.md`
- `docs/wiki/en/storage-model.md`
- `docs/wiki/en/roadmap-mvp.md`
- `docs/wiki/en/glossary.md`

Why it matters:

- turns the Karpathy-style LLM Wiki pattern into a repo-specific schema
- establishes the rule that stable decisions must be filed back into the wiki
- creates the initial knowledge skeleton for the resident desktop agent product

## [2026-06-29] design | add wiki maintenance standards into the wiki itself

Added an in-wiki standards page so future contributors can find the governing rules directly inside the wiki without depending only on the repository-root schema.

Updated pages:

- `docs/wiki/en/wiki-standards.md`
- `docs/wiki/en/index.md`

Why it matters:

- turns key `AGENTS.md` rules into a directly referenceable wiki page
- embeds bilingual mirroring, index, log, and update workflow standards into the wiki itself

## [2026-06-29] decision | narrow the product direction to content assembly plus WeChat draft publishing

Shifted the project baseline from a general office desktop agent to a content-assembly and WeChat Official Account web draft publishing agent, and added pages for the content pipeline, canonical content package, media assets, publishing workflow, and publishing safety.

Updated pages:

- `AGENTS.md`
- `docs/wiki/en/index.md`
- `docs/wiki/en/overview.md`
- `docs/wiki/en/product-vision.md`
- `docs/wiki/en/architecture.md`
- `docs/wiki/en/roadmap-mvp.md`
- `docs/wiki/en/content-pipeline.md`
- `docs/wiki/en/content-package.md`
- `docs/wiki/en/media-assets.md`
- `docs/wiki/en/wechat-publishing-workflow.md`
- `docs/wiki/en/publishing-safety.md`

Why it matters:

- narrows the MVP to a stable single-channel loop with human-confirmed final publish
- establishes the canonical content package and channel-adapter baseline for future work

## [2026-06-30] design | add implementation modules, repository structure, and interface contracts

Extended the current product architecture into an implementation-ready blueprint by adding module responsibilities, recommended repository structure, and key interface contracts.

Updated pages:

- `docs/wiki/en/implementation-modules.md`
- `docs/wiki/en/repository-structure.md`
- `docs/wiki/en/interface-contracts.md`
- `docs/wiki/en/index.md`

Why it matters:

- moves the design from architecture description toward implementation readiness
- provides direct guidance for codebase scaffolding and schema definition
