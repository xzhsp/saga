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

## [2026-06-30] implementation | wire Content Pipeline, Publishing Runtime, Observation, and Safety into the publish loop

Following the recommended order from `implementation-modules.md`, the content pipeline, publishing runtime, observation/verifier, and safety guard were expanded and then composed into a single end-to-end execution loop inside `/tasks/publish`.

Main changes:

- `content_pipeline/assembler.py`: title fallback, Markdown heading detection, summary length clipping, trailing summary block, and normalization of user-supplied images
- `publishing_runtime/runtime.py`: full action surface (`open_wechat_editor / fill_title / fill_summary / fill_body_blocks / upload_image / insert_image / set_cover / save_draft / wait`) backed by an in-process state machine, action history, and state-aware observations
- `observation/verifier.py`: per-step verifier returning `success / retryable_failure / hard_failure / needs_human_confirmation`
- `safety/guard.py`: action whitelist, mandatory human confirmation for final publish, drift pause, and a consecutive failure circuit breaker
- `api/tasks.py`: publish pipeline now captures before/after observations, runs the verifier, and stops on non-success outcomes
- `storage/repository.py`: new `verifications` table

Why it matters:

- promotes the wiki's key modules from descriptions to a runnable skeleton, covered by unit and integration tests
- `/tasks/publish` now surfaces explicit run states for missing fields or guard blocks instead of always reporting `completed`

## [2026-06-30] implementation | bring up the real Playwright publishing runtime

Promoted the publishing runtime from a pure in-memory simulator to a pluggable pair: the original simulator stays as the offline/test default, and a new `PlaywrightPublishingRuntime` provides the real browser execution path.

Main changes:

- `publishing_runtime/playwright_runtime.py`: synchronous Playwright runtime with a persistent user-data dir and per-step screenshots into the run artifact directory
- `publishing_runtime/selectors.py`: central WeChat editor selectors for future drift maintenance
- `publishing_runtime/factory.py`: simulator/playwright selection via `SAGA_PUBLISHING_RUNTIME` env var or explicit args
- `app.py`: `create_app` now takes `runtime_factory` and `artifact_root`; the publish flow goes through the factory
- `api/tasks.py`: publish flow explicitly drives `set_run_context / start / stop` lifecycle
- `scripts/playwright_smoke.py`: developer smoke entry to verify the real WeChat Web flow end-to-end
- `pyproject.toml`: optional `playwright` dependency added

Why it matters:

- the project can now reach the real WeChat Web editor for the first time
- a FakePage harness lets unit tests cover the full action chain without a real browser
- LLM, media assets, and desktop work can build on a stable runtime contract

## [2026-06-30] implementation | introduce ContentBrain and the LLM rewrite path

Promoted content assembly from rule-based segmentation to a swappable `ContentBrain` protocol and shipped the first LLM implementation.

Main changes:

- `content_pipeline/brain.py`: defines `ContentBrain` / `LLMClient` protocols plus `RawInput` / `Outline` models
- `content_pipeline/rule_brain.py`: lifts the original rule logic into `RuleBasedContentBrain`, used as default and as the LLM fallback
- `content_pipeline/llm_brain.py`: `LLMContentBrain` built on a single prompt with strict JSON parsing; any parse/validation error falls back immediately
- `content_pipeline/llm_clients/openai_client.py`: first LLM client; credentials come from environment variables
- `content_pipeline/brain_factory.py`: selects rule/llm via `SAGA_CONTENT_BRAIN` and the provider via `SAGA_LLM_PROVIDER`
- `content_pipeline/assembler.py`: now takes an optional brain and merges its Outline into the ContentPackage
- `deerflow_adapter/`: new `DeerFlowAdapter` that wraps any ContentBrain; replacing it with a real DeerFlow call later does not touch other modules
- `app.py` + `api/tasks.py`: uses `brain_factory` to build a brain per request
- `scripts/llm_brain_smoke.py`: developer smoke entry point
- `pyproject.toml`: optional `openai` dependency added

Why it matters:

- content assembly now has a real LLM rewrite path while staying offline-capable by default
- DeerFlow is finally an adapter point rather than an early assumption
- LLM failures degrade gracefully to the rule-based path instead of stalling the publish loop

## [2026-06-30] implementation | wire the media assets pipeline and image/cover publishing actions

Promoted images and cover from placeholder fields into a real capability: extract images from the article URL, normalize user-supplied images, archive everything locally by content hash, and have the publish pipeline actually upload images, insert them, and set the cover.

Main changes:

- `media_assets/extractor.py`: stdlib-only `<img>` extractor that resolves relative URLs, skips data URLs and 1x1 placeholders, and accepts an injectable HTTP fetcher
- `media_assets/normalizer.py`: normalizes user image entries into `NormalizedImage` records with default role/source/asset_id
- `media_assets/archive.py`: content-hash keyed on-disk image archive; remote download and local copy share the same persistence path; identical bytes are stored once
- `media_assets/cover.py`: template cover generator; renders title with Pillow when available, falls back to a stdlib pure-Python PNG writer
- `media_assets/pipeline.py`: orchestrates extract → archive → cover selection, with `build_default_media_pipeline` and the `SAGA_TEMPLATE_COVER` switch
- `content_pipeline/assembler.py`: accepts an optional `media_pipeline` and now fills `ContentPackage.images` and `cover_image` for real
- `api/tasks.py`: publish pipeline dynamically inserts `upload_image / insert_image / set_cover` steps based on the content package; the 5-step order stays unchanged when there are no images
- `storage/repository.py`: new `image_assets` table that persists per-task asset metadata
- `app.py`: `create_app` accepts `media_pipeline_factory`, defaulting to `build_default_media_pipeline`
- `scripts/media_assets_smoke.py`: developer smoke entry point
- `pyproject.toml`: new optional `media` group (`httpx`, `Pillow`)

Why it matters:

- `ContentPackage.images` / `cover_image` are produced for the first time by a real pipeline covered by unit tests
- the publish pipeline can upload images, insert them, and set the cover when assets exist; image-less runs still execute the original 5 steps
- template cover generation is opt-in, keeping the cover slot as a human-review point in line with `media-assets.md` priorities

## [2026-06-30] implementation | land the desktop-facing API and a local console UI

Turned the desktop side from a description into a usable entry point. Built the stable layer that sits below a future Electron shell: new task list / task detail / run detail / human-confirmation endpoints, plus a minimal local HTML console that consumes them.

Main changes:

- `api/tasks.py`: new `GET /tasks` (list), `GET /tasks/{task_id}` now includes `runs` and `image_assets`, `GET /runs/{run_id}` (full evidence chain), `POST /tasks/{task_id}/confirm` (human confirmation)
- `storage/repository.py`: new `list_tasks` and `list_task_runs` queries
- `desktop/__init__.py` + `desktop/static/index.html`: minimal local console for creating tasks, previewing the content package, triggering publish, inspecting steps + verifications, and confirming
- `app.py`: mounts `desktop_router`; `/` serves the console HTML

Why it matters:

- users can finally see, in a browser, what they created, what draft was assembled, how far it got, and where it waits for their confirmation
- the API is the stable desktop contract; swapping the HTML console for Electron later is only a UI change
- "human confirmation before final publish" is no longer a verbal rule but a real endpoint aligned with `publishing-safety.md`

## [2026-07-01] implementation | ship the local demo bootstrap and first-time QR login flow

Stitched the existing modules into a single "runs on your machine" demo path: one-shot bootstrap, isolated first-time scan login, and reuse of a persisted session.

Main changes:

- `scripts/login_wechat.py`: standalone first-time QR login script; defaults the session to `~/.saga/playwright-user-data/`; rerun whenever the session expires
- `scripts/run_demo.sh`: one-shot bootstrap that builds the venv, installs deps, installs Chromium, detects whether a session exists, and starts uvicorn
- `publishing_runtime/factory.py`: default user-data-dir now `~/.saga/playwright-user-data` with `~` expansion, kept in sync with `login_wechat.py`
- `docs/DEMO.md`: three-step run guide (bootstrap → scan → start service) plus LLM toggle, template cover toggle, re-login, and known boundaries

Why it matters:

- the project now has a reproducible "produce a real WeChat draft on your laptop" path
- QR login is isolated from the publish flow, so a session expiry no longer stalls the whole pipeline
- the "never auto-click final publish" rule from `publishing-safety.md` is now reinforced by the demo doc as well as the code
