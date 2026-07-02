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

## [2026-07-01] implementation | Calibrate editor URL and real selectors (personal subscription account)

Captured the real DOM for the first time and discovered that our hardcoded `?action=edit&type=10&isMul=1` had been silently redirected back to the home page — the editor URL now requires the currently logged-in token. Based on the captured page (`media/appmsg_edit_v2_gray.html`, personal subscription account), the selector layout and URL composition were fully realigned.

Main changes:

- `publishing_runtime/selectors.py`: dropped the stale `new_article_url` / `title_input` / `body_editor` fields; introduced `home_url` + `editor_url_template` with a `{token}` placeholder; replaced title / summary / body iframe / "save as draft" button / "saved" toast with real id/name anchors from the live DOM
- `publishing_runtime/playwright_runtime.py`: `open_wechat_editor` now navigates to the home page, extracts the token from URL/HTML, and only then jumps to the composed editor URL; `fill_title` targets the ProseMirror `contenteditable` overlay (the real title is a rich-text div, not a textarea); `fill_body_blocks` reaches the UEditor iframe body via `frame_locator`
- `scripts/open_wechat_editor.py`: new helper that reuses the persisted session, opens the real editor, and keeps the window alive for future DOM inspection
- `scripts/run_demo.sh`: Chromium detection now checks the actual binary path instead of just the cache directory, avoiding false positives when the folder exists but is empty

Why it matters:

- The runtime URL moved from "guessed old params" to "resolved at runtime"; account switches or token rotations no longer silently drop us back to the home page
- ProseMirror + iframe are the two big traps of the subscription-account editor; handled in one pass so future drift only touches `selectors.py`
- Real WeChat draft saving is now genuinely reachable via `--real`, without editing the runtime on every reboot

## [2026-07-01] implementation | Fix body-editor selector (mock-iframe, not real iframe)

The first live `--real` run timed out after 30s on the body `fill`, with the stack showing `waiting for locator("body.ProseMirror, body[contenteditable]")`. Inspecting the real DOM revealed that `#edui1_iframeholder` is not a real `<iframe>` — it is a UEditor "mock-iframe" made of nested `<div>` nodes, so `frame_locator("#edui1_iframeholder iframe")` could never resolve.

Main changes:

- `publishing_runtime/selectors.py`: dropped `body_editor_frame`; `body_editor_content` is now `#edui1_iframeholder div.ProseMirror[contenteditable='true']`, targeting the ProseMirror region inside the mock-iframe directly.
- `publishing_runtime/playwright_runtime.py`: `fill_body_blocks` no longer uses `frame_locator`; it injects HTML via `page.eval_on_selector(...)` into `el.innerHTML` and dispatches an `input` event (ProseMirror only registers changes on `input`). `page.fill` remains as a plain-text fallback.
- `tests/unit/test_playwright_runtime.py`: `FakePage` gained an `eval_on_selector` stub so the new path is covered.

Why it matters:

- Unblocks the `--real` pipeline, which previously 500'd after a 30s timeout on the body step.
- Codifies the fact that the current WeChat subscription-account editor is ProseMirror-in-mock-iframe, so future rich-text drift is a one-layer fix.

## [2026-07-01] implementation | Desktop console: run timeline + screenshot viewer

The "run history" panel used to be a two-column step/status table plus a floating list of verification strings, which made it hard to confirm — after a successful `--real` run — whether each step actually landed on the page. It is now a timeline: every step is a card that fuses its action event, verification, and observation (including screenshot) in one place.

Main changes:

- `api/tasks.py`: new `GET /runs/{run_id}/artifacts/{filename}` endpoint that only serves files inside `artifact_root/{run_id}/`, rejecting `..` and slashes to prevent path escape.
- `desktop/static/index.html`: `showRun` fully rewritten; each step is a card that shows `step_id`, `page_state`, `page_url`, action details, and verification reason, with the observation screenshot rendered as a thumbnail on the right — click for a fullscreen lightbox. Color coding for success / needs-human / failure.
- `tests/integration/test_task_api.py`: two new integration tests — artifact happy-path and path-traversal rejection.

Why it matters:

- First-class support for eyeballing "did this step really change the page?" — turning the previous informal "check if screenshots are consecutive" into a one-click flow.
- Artifact serving contract is nailed down to `artifact_root/{run_id}/`, so the same endpoint can back an Electron shell or remote inspection later.
- Silent selector drift (action reports `ok` but the page did not move) is now cheap to catch by scanning thumbnails.

## [2026-07-01] implementation | Auto-load `.env.local`, wire DeepSeek V4

User has already funded DeepSeek V4 and wants to stop exporting `SAGA_*` / `OPENAI_*` variables into every new shell. Option 1 was chosen: teach `scripts/run_demo.sh` to auto-source a repo-local `.env.local`, so credentials are set once and reused.

Main changes:

- `scripts/run_demo.sh`: after `cd "$ROOT"` and before dependency install, auto-source `$SAGA_ENV_FILE` (default `$ROOT/.env.local`) with `set -a; source; set +a` so bare `KEY=value` lines still export. Precedence is now enforced as CLI flag > file > pre-existing shell env > script default — `--simulator` / `--real` set `SAGA_RUNTIME_CLI_OVERRIDE=1`, which prevents an `.env.local`-supplied `SAGA_PUBLISHING_RUNTIME` from overriding an explicit flag.
- New `.env.local.example`: template defaults to DeepSeek V4 (`OPENAI_BASE_URL=https://api.deepseek.com`, `SAGA_OPENAI_MODEL=deepseek-chat`) and documents `SAGA_CONTENT_BRAIN`, `SAGA_LLM_PROVIDER`, plus the optional `SAGA_PUBLISHING_RUNTIME`, `SAGA_TEMPLATE_COVER`, `SAGA_DEMO_PORT`.
- `.gitignore`: ignore `.env.local` and `.env.local.*` while explicitly re-allowing `.env.local.example`, so real secrets can never be committed.
- `docs/DEMO.md`: the "switch to LLM" section is rewritten to point at `cp .env.local.example .env.local`, and now includes the DeepSeek default block and the precedence rules.

Why it matters:

- DeepSeek V4 plugs in via the OpenAI-compatible protocol with zero Python changes.
- Opening a fresh terminal no longer requires memorising five environment variables — scan-once login plus `./scripts/run_demo.sh --real` is enough.
- The `SAGA_CONTENT_BRAIN=rule` fallback stays intact, so the closed-loop demo still works when the LLM is misconfigured or unreachable.

## [2026-07-01] fix | `save_draft` uses a multi-signal poll instead of a zero-wait toast check

On `--real` the last step consistently ended in `save_draft retryable_failure / unexpected_status=retry`. Root cause: after clicking the save-draft button we immediately called `page.is_visible("#js_save_success")`. Playwright's `is_visible` is a zero-wait check and the WeChat toast is rendered on a short delay, so the check almost always fired before the toast existed. On personal subscription accounts, the toast id also does not always match the enterprise-account version — pinning success on a single selector is too fragile.

Main changes:

- `publishing_runtime/playwright_runtime.py`: extracted `_wait_for_save_success(page)`, which polls up to `save_draft_wait_seconds` (default 8s) for three independent success signals; the first hit wins:
  1. `save_draft_success_toast` (`#js_save_success`, legacy selector)
  2. `save_draft_success_text` (`text=/保存成功|已保存|草稿保存成功|保存草稿成功/`, cross-account localized fallback)
  3. `save_draft_url_marker` (`appmsgid=` appearing in the URL, i.e. the server assigned a draft id — the most reliable signal on personal subscription accounts)
- `publishing_runtime/selectors.py`: added the three selectors and the wait budget to `WeChatSelectors`, keeping any future UI drift a one-file change.
- The successful `save_draft` action event now records `success_signal=toast|text|url`, so replayed runs make it obvious which cue fired.

Why it matters:

- Eliminates the spurious retry at the end of the `--real` pipeline — retryable_failure now only appears when all three signals stay silent for 8 full seconds.
- Covers the three account types (personal subscription / subscription / service) whose editors surface save-success differently.
- Sets up a reusable "short poll + multiple cues" pattern for the future `final_publish` step (which still requires explicit human confirmation).

## [2026-07-01] fix | body injection, image upload/insert, and per-step retry

After the previous round unblocked `save_draft`, three visible gaps remained on the `--real` path: the article body kept landing empty, the cover image was never actually inserted, and a failed step forced a full-run rerun. This round closes all three.

Main changes:

- `publishing_runtime/playwright_runtime.py`:
  - `fill_body_blocks` now runs a three-strategy ladder — `execCommand_insertHTML` → direct `innerHTML` assignment → plain-text `page.fill` — and validates the outcome via `inner_text`. If every strategy leaves the editor empty it returns `status=retry` with a `strategies_tried` list; the successful action event carries a `strategy` field so replays make it obvious which path won.
  - `upload_image` walks the `image_uploader_candidates` allowlist, first clicking `image_toolbar_button` and then trying `set_input_files` per candidate. The winning selector is recorded on the action event; a miss returns `uploader_not_found` instead of silently passing.
  - `insert_image` extracts `_confirm_image_modal`, which fast-clicks the "Insert" button once and only falls back to polling for `image_modal_wait_seconds` if that misses. A total miss returns `insert_pending` instead of faking success.
- `publishing_runtime/selectors.py`: introduced `image_toolbar_button`, `image_uploader_candidates` (tuple), `image_modal_confirm_button`, `image_modal_thumbnail`, and `image_modal_wait_seconds`; retired the single-selector `image_uploader` field.
- `observation/verifier.py`: `uploader_not_found` and `insert_pending` both classify as `retryable_failure`, aligning with the multi-signal semantics already used for `save_draft`.
- `api/tasks.py`: extracted `_execute_pipeline()` / `_run_snapshot()`, and added `POST /runs/{run_id}/steps/{step_id}/retry`. A retry always reruns the entire pipeline from `step_order=1` while reusing existing `step_id`s via `existing_steps_by_order`, so the run history stays linear. Completed steps and missing content_packages are both rejected with 409.
- `desktop/static/index.html`: every non-completed / non-pending step card in the run view now exposes a "重试从此步开始" button, wrapped in the existing `withBusy` guard so users can't double-fire.
- Added unit tests `test_fill_body_blocks_reports_strategy_on_success` and `test_fill_body_blocks_retry_when_no_strategy_lands`, plus integration tests `test_retry_step_reruns_from_failed_step` and `test_retry_step_rejects_completed_step`. Full `pytest`: 111 passed.

Why it matters:

- Drafts no longer land with an empty body — ProseMirror actually accepts our content, and when it doesn't we can see exactly which strategy failed.
- Cover-image upload/insert moves from "silent failure" to "explicit retryable_failure + recorded selector", so future personal-subscription editor drift is a one-file selector fix.
- A failed step no longer forces a full-run restart from the UI: the frontend guards against double-clicks with `withBusy`, and the backend keeps `step_id` continuity so the run history stays coherent.

## [2026-07-01] fix | personal-subscription image picker: select thumbnail, then confirm

When we re-ran `--real`, `upload_image` was now correctly landing on `input.js_upload_file[type='file']`, but `insert_image` consistently reported `insert_pending / image_modal_confirm_not_clicked`. Root cause: the personal-subscription editor's image-picker modal renders a thumbnail grid first — a thumbnail must be clicked to enable the confirm button — and the confirm button's class + label drifts between editor builds. Fast-clicking a single hard-coded selector was never going to be reliable.

Main changes:

- `publishing_runtime/selectors.py`: expanded the single `image_modal_confirm_button` / `image_modal_thumbnail` fields into two candidate tuples — `image_modal_confirm_candidates` (WeUI primary buttons + `确定` / `下一步` / `插入` text buttons) and `image_modal_thumbnail_candidates` (prefer the `.selected` tile, then common media-grid / img-picker / `js_image_item` / `js_img_item` fallbacks). `image_modal_wait_seconds` bumped to 12s so the first library fetch has enough time.
- `publishing_runtime/playwright_runtime.py`: rewrote `_confirm_image_modal` to poll for any visible thumbnail within the budget → click it (best-effort) → iterate through confirm candidates and click the first visible one. The return type shifted from `bool` to `{clicked, confirm_selector, thumbnail_selector, confirm_tried}`, and `insert_image` now records all of these on the action event, so the run history shows exactly which selector clicked or which candidates were attempted.
- `tests/unit/test_playwright_runtime.py`: `FakePage.is_visible` now understands the "modal is live" state — once `uploaded_files` is non-empty, WeUI primary / `js_dialog_confirm` selectors return visible, matching the real editor's "upload triggers modal" flow. Full `pytest`: 111 passed.

Why it matters:

- Kills the reproducible `image_modal_confirm_not_clicked` on `--real`; both images now land inside the article body.
- Confirm and thumbnail selection collapse into tuples, so the next WeChat class-name or button-text drift is a selectors-only change.
- Failure diagnostics upgrade from a single `insert_pending` line to a `confirm_tried` list + `thumbnail_selector`, so the run history alone is enough to pin down the next regression.

## [2026-07-01] feature | task deletion: single-row + bulk clear

Iterating on `--real` piled up a lot of throwaway tasks; the task list got long enough that finding the current one became annoying. We wired up a proper delete path that removes the task, every child row, and the run's on-disk screenshots in a single request.

Main changes:

- `storage/repository.py`: added `delete_task(task_id)`, which manually cascades across `task_runs / steps / action_events / observations / verifications / image_assets` (SQLite does not honour FK cascades by default). Returns `{deleted, run_ids}` so callers can clean up disk artifacts.
- `api/tasks.py`: added `DELETE /tasks/{task_id}`. On top of the DB cascade, it `rmtree`s each `artifact_root / run_id` directory and defensively validates the path via `Path.relative_to` to prevent traversal from a crafted run id. Missing tasks return 404.
- `desktop/static/index.html`: every task row now carries a small "删除" (delete) button on the right, with `stopPropagation` so it does not select the row; the panel also gains a "清空全部" (clear all) button. Bulk clear fans out `Promise.allSettled` deletes and reports partial failures. If the currently-shown task is deleted, the detail and run panels reset to their default prompt.
- Added unit tests `test_repository_delete_task_cascades` / `test_repository_delete_task_missing_returns_false`, and integration tests `test_delete_task_removes_task_and_artifacts` / `test_delete_task_missing_returns_404`. Full `pytest`: 115 passed.

Why it matters:

- The task list is trivially reset between debugging sessions.
- Only `artifact_root` subtrees are removed — `SAGA_PLAYWRIGHT_USER_DATA` (the WeChat login session) stays intact, so users do not have to re-scan the QR code after a cleanup.
- The cascade lives in the repository layer, so any future batch endpoint (e.g. `POST /tasks/purge`) reuses it without duplication.

## [2026-07-01] design | seed Skills / Middleware / Memory skeletons

After ruling out a full DeerFlow 2 integration (too heavy, wrong shape) and Helixent (wrong language stack), we chose to port only the *ideas* from open-source harnesses and grow three pure-Python skeletons inside `agent_service`. Phase 1 lands the skeletons only; the main pipeline is not touched.

Main changes:

- New wiki pages: `docs/wiki/{zh,en}/skills-system.md`, `middleware.md`, `memory.md`. Both `index.md` files register the three entries.
- `content_pipeline/skills.py`: `Skill` and `SkillRegistry`. Scans `services/agent_service/skills/*/SKILL.md`, reads YAML frontmatter (`name / description / triggers`) plus a Markdown body. `match(raw)` filters by `triggers`; the default `injection_limit` is 3. `render_prompt_section` produces a Chinese lead-in followed by `### <name>\n<body>` blocks. To avoid pulling in PyYAML, we ship a tiny frontmatter parser that only handles `key: value` and one-level `- item` lists.
- `content_pipeline/middleware.py`: a `PipelineContext` dataclass (`task_id / run_id / raw / metrics / extras`), a `Middleware` Protocol with seven hooks, and `MiddlewareChain`. `before_*` runs in registration order, `after_*` in reverse (onion model), `on_error` runs in order with per-middleware isolation. Every non-`on_error` hook exception is caught and logged as a warning so observability hooks cannot poison the main path.
- `content_pipeline/memory.py`: `MemoryEntry` (max 200 chars) plus `MemoryStore(path)` exposing `load / add / all / match(limit=5)`. Entries with `category == "safety_override"` are dropped at load time. Writes go through `tempfile` + `os.replace` for atomicity; the parent directory is auto-created. Phase 1 ranks by `created_at desc` — no semantic retrieval yet.
- New unit tests: `test_skills_registry.py` (8), `test_middleware_chain.py` (7), `test_memory_store.py` (7). Full `pytest`: 137 passed (previously 115 + 22 new).

Why it matters:

- Phase 1 adds skeletons only. `_execute_pipeline` is unchanged, so regression risk is zero.
- Compatible with the Helixent / Claude Code `SKILL.md` ecosystem — future community skill packs drop in without conversion.
- `MiddlewareChain` gives Phase 2 a single ingress for wiring `SafetyGuard.report_drift`, per-stage timing, and future langfuse-style tracing into the pipeline.
- Memory and SQLite have clean roles: SQLite is "replayable runtime evidence"; `~/.saga/memory.json` is "prompt-layer user preferences". No overlap, no confusion.

## [2026-07-01] design | Phase 2 starting line: observation.md and two seed skills

Before we open Phase 2 (`LLMContentBrain` consuming skills / memory, `_execute_pipeline` wired to `MiddlewareChain`), document the three-layer observation split and seed `SkillRegistry` with real content.

Main changes:

- New wiki page: `docs/wiki/{zh,en}/observation.md`. Locks down the responsibility boundary between `steps` / `verifier` / `middleware`; pins `SafetyBridgeMiddleware`'s forwarding rules, the drift threshold, and the `ctx.metrics` namespace convention so Phase 2 does not invent terminology on the fly. Both `index.md` files register the new page.
- Two seed skills: `services/agent_service/skills/wechat-headline/SKILL.md` (max 22 CJK chars; avoid question marks, emoji, click-bait words; prefer Arabic numerals) and `wechat-summary/SKILL.md` (60–120 CJK chars; declarative sentence ending; drop filler leads like "本文将 / 接下来我们"). Both follow the YAML frontmatter + Markdown body layout defined in Phase 1.
- New unit tests `tests/unit/test_seed_skills.py` (3 cases): `SkillRegistry` loads both skills from the real folder, `match(article_text)` hits both, and `render_prompt_section` injects both bodies (including the numeric anchors `22` / `120`). Full `pytest`: 140 passed (previously 137 + 3 new).

Why it matters:

- The three observation layers now have a written contract; Phase 2 will not stall on "which layer owns this decision" when wiring `SafetyBridgeMiddleware`.
- The skills folder is no longer empty; the Phase 2 LLM integration test will have real content, and once `LLMContentBrain` consumes skills we can directly observe the extra editorial-tips section in the prompt.
- Seed skills cover only the two highest-value actions (headline, summary). We avoid inventing many rules upfront; Phase 2 iterates once real runs surface failure modes.



## [2026-07-01] implementation | Phase 2: SkillRegistry into LLMContentBrain + MiddlewareChain wired to _execute_pipeline

With observation.md and the two seed skills in place, Phase 2 lands its three strands: `SkillRegistry` feeding the LLM brain, the built-in middleware trio, and `_execute_pipeline` driven by a `MiddlewareChain`.

Main changes:

- `content_pipeline/llm_brain.py`: `LLMContentBrain.__init__` now takes an optional `skills: SkillRegistry`; `_build_prompt` prepends `render_prompt_section(match(raw))` when a registry is provided. When no skill matches, the prompt is unchanged.
- `content_pipeline/brain_factory.py`: accepts a `skills_dir` argument, honors the `SAGA_SKILLS_DIR` env var, and defaults to `services/agent_service/skills`. Only the `SAGA_CONTENT_BRAIN=llm` branch instantiates the registry and loads from disk.
- `content_pipeline/middlewares.py`: introduces the built-in trio `LoggingMiddleware` / `TimingMiddleware` / `SafetyBridgeMiddleware(guard, drift_threshold=3)`. Timing keys live under the `timing.` namespace, and Safety moves `record_success` / `record_failure` / `report_drift` out of the main loop into the middleware, while recording `safety.drift_hits` into `ctx.metrics`.
- `api/tasks.py`: `publish_task` / `retry_step` build a chain and context via `_build_default_chain(guard)` + `_build_pipeline_context(task_id, run_id, task)` and pass them into `_execute_pipeline`, which now fires `before_pipeline / before_action / after_action / on_error / after_pipeline`. Direct `guard.record_success/failure` calls are removed from the main loop. `chain` / `ctx` default to safe fallbacks so historical direct callers still work. `SAGA_DRIFT_THRESHOLD` can override the drift threshold (default 3).
- Adds `tests/integration/test_pipeline_middleware.py`: with a shared `SafetyGuard`, running `_execute_pipeline` twice proves that a first-run `retryable_failure` accumulates through `SafetyBridgeMiddleware` and triggers `report_drift`, and the second run is short-circuited to `blocked` by `evaluate`. Also verifies `TimingMiddleware` writes `timing.action.open_wechat_editor_ms` into `ctx.metrics`.
- Test coverage: `test_middlewares.py` (7 cases), `test_llm_brain.py` gains 2 cases for skill-injection and no-match. Full `pytest`: 151 passed (Phase 1 + seed skills was 140; Phase 2 adds 11).

Why it matters:

- The three observation layers are finally live end-to-end: steps carry structure, the verifier carries decisions, middleware handles the SafetyGuard/Timing/Logging cross-cuts; the main loop is back to "decide → execute → record → notify middleware".
- `LLMContentBrain` now consumes editorial norms from the skills folder; `wechat-headline` / `wechat-summary` are promoted from seed docs into actual prompt content.
- `SafetyBridgeMiddleware` decouples drift detection from `_execute_pipeline`'s if-else. Future integrations (langfuse, tracing, audit) only need another middleware — the main loop stays untouched.

## [2026-07-02] design | Record DeerFlow-inspired abstractions as deferred backlog

With the self-authored harness in place, extract 10 further abstractions from DeerFlow (Plan-as-object, Streaming Event Bus, Prompt Template Registry, Plan Review Gate, Checkpoint/Resume, Role Split, Reflection, Tool Binding, RAG, MCP) and score priority. 4 ★ items + 3 ◐ items enter the candidate pool; 2 ✗ items are rejected.

Main changes:

- `docs/wiki/en/roadmap-mvp.md` appends a "Deferred Backlog: DeerFlow-Inspired Abstractions" section covering the candidate pool and revisit triggers (main pipeline stable ≥ 1 week, UI signals about missing progress or intervention, or 3+ incidents from lack of checkpoints).
- `docs/wiki/zh/roadmap-mvp.md` mirrors the change.

Why it matters:

- Explicitly parks the work to prevent scope drift, while preserving concrete revisit triggers so the return-to-evaluate decision has real signal behind it.
- Repositions DeerFlow from "framework dependency" to "abstraction reference list", consistent with the project's self-authored stance.
