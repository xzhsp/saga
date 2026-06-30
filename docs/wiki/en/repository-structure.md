# Repository Structure

This page defines the recommended repository structure for implementation.

## Purpose

Map the system modules into a maintainable project layout so implementation does not drift into an ad hoc directory shape.

## Current Decision

The MVP should use a monorepo-style structure with separated frontend, backend, documentation, and local data schema layers.

## Recommended Layout

```text
repo-root/
├── AGENTS.md
├── docs/
│   └── wiki/
├── apps/
│   └── desktop/
│       ├── package.json
│       ├── src/
│       │   ├── main/
│       │   ├── preload/
│       │   └── renderer/
│       └── assets/
├── services/
│   └── agent_service/
│       ├── pyproject.toml
│       └── src/
│           └── agent_service/
│               ├── app.py
│               ├── config/
│               ├── api/
│               ├── session/
│               ├── orchestration/
│               ├── deerflow_adapter/
│               ├── content_pipeline/
│               ├── media_assets/
│               ├── publishing_runtime/
│               ├── observation/
│               ├── safety/
│               ├── storage/
│               └── models/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── scripts/
└── artifacts/
```

## Directory Notes

### `apps/desktop/`

Desktop app code:

- `main/` Electron main process
- `preload/` bridge layer
- `renderer/` UI code

### `services/agent_service/`

Background service code:

- `api/` external API surface
- `session/` task state machine
- `orchestration/` coordination logic
- `deerflow_adapter/` DeerFlow integration
- `content_pipeline/` content assembly
- `media_assets/` images and covers
- `publishing_runtime/` WeChat publishing execution
- `observation/` observation and verification
- `safety/` safety governance
- `storage/` SQLite and artifact persistence
- `models/` data models and schemas

### `tests/`

Test layering:

- `unit/` module-level tests
- `integration/` cross-module flow tests
- `fixtures/` example articles, images, and page snapshots

### `artifacts/`

Local runtime-generated files such as:

- screenshots
- cover images
- extracted images
- debug outputs

During the MVP stage, runtime artifacts should not be mixed into source directories.

## Structure Principles

- separate frontend and backend code
- organize domain modules by responsibility instead of stacking by technical layer only
- keep data models centralized
- keep tests and fixtures explicitly layered
