# Storage Model

This page defines the persistence strategy for the MVP stage.

## Purpose

Provide a unified base for content-assembly state management, publishing debugging, history inspection, replay, and later learning layers.

## Current Decision

The MVP uses:

- `SQLite` for structured metadata
- the local filesystem for screenshots, crops, draft assets, execution attachments, and other artifacts

## Structured Objects

Suggested core objects:

- `tasks`
  the user-facing task object representing a content-to-publishing goal

- `task_runs`
  a concrete execution instance for a task

- `steps`
  atomic steps covering content-assembly or publishing work and their execution state

- `content_packages`
  the canonical content-package object produced before publishing

- `action_events`
  execution records for each real publishing action

- `observations`
  captured pre/post execution observations

- `artifacts`
  file references for screenshots, local crops, log snippets, cover images, and extracted images

## Design Principles

- separate metadata from large payloads
- separate task flow, content flow, action flow, and evidence flow
- make it possible to reconstruct a full run timeline

## Why Not A Heavier System Yet

The MVP does not need:

- distributed databases
- object storage services
- vector databases
- complex event buses

SQLite is sufficient for initial design validation and reduces debugging complexity.

## Future Evolution

When run volume, artifact scale, and retrieval needs increase, evaluate:

- local full-text search
- structured replay indexing
- channel-adaptation rule distillation or an experience-memory layer
