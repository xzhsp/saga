# High-Level Architecture

This page defines the main system layers and the position of DeerFlow 2 inside the stack.

## Purpose

Keep content orchestration decoupled from publishing execution so the product does not become tightly bound to any single framework or channel.

## Current Decision

The system is divided into six layers:

1. `Desktop App`
2. `Agent Service`
3. `DeerFlow Adapter`
4. `Publishing Runtime`
5. `Safety Guard`
6. `Storage + Replay`

## Layer Descriptions

### Desktop App

The visible product shell. It is responsible for:

- accepting content-input tasks
- showing content-assembly state, publishing state, and history
- previewing the draft package
- surfacing risk prompts and human-confirmation controls

### Agent Service

The local background service. It is responsible for:

- organizing content-input context
- calling DeerFlow for analysis, rewriting, enrichment, and publishing planning
- maintaining content-assembly and publishing state machines
- translating orchestration results into internal content-package and publishing-action protocols

### DeerFlow Adapter

A clear adapter layer rather than a whole-system dependency. It is responsible for:

- mapping project context into DeerFlow-consumable inputs
- mapping DeerFlow outputs into system-standard structures
- isolating DeerFlow internals so the system remains replaceable

### Publishing Runtime

The publishing execution infrastructure. It is responsible for:

- opening and operating the WeChat Official Account web backend
- filling title, summary, body, and images
- handling upload, editor filling, and draft save actions
- recording observations and action evidence during publishing

### Safety Guard

The risk-control and execution-governance layer. It is responsible for:

- action whitelisting
- dangerous-action confirmations
- app drift interception
- retry circuit breaking
- low-confidence pauses

### Storage + Replay

The persistence layer. It is responsible for:

- saving tasks, steps, actions, observations, and state
- saving screenshots, crops, and execution evidence
- supporting debugging, replay, and future learning layers

## Position Of DeerFlow 2

`DeerFlow 2` is used only as the `Agent Brain` or orchestration layer. It is not responsible for:

- publishing-channel login or runtime governance
- raw web editor action execution
- product-level safety boundaries
- evidence replay or local storage architecture

## Architecture Principles

- the model may only affect the system through controlled tools
- publishing actions must use structured schemas, not free-form execution
- content assembly must produce a canonical content package before channel-specific publishing starts
- every step must have before/after observation and outcome judgment
- product-critical capabilities depend on our runtime and safety layers, not on framework defaults
