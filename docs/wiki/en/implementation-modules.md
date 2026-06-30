# Implementation Modules

This page summarizes the core implementation modules, their responsibilities, deployment shape, and functional scope.

## Purpose

Translate the product architecture into buildable modules so implementation can start from an execution-oriented view.

## Current Decision

During the MVP stage, the system uses a local single-machine deployment model rather than a distributed cloud setup. The recommended deployment shape is:

- one local desktop app
- one local background service
- several domain modules running inside the background service
- one local SQLite plus filesystem persistence layer

## Module List

### Desktop App

Responsibilities:

- user input surface
- draft preview
- publishing progress display
- human confirmation and takeover

Deployment:

- local standalone process
- recommended stack: `Electron`

Core Functions:

- receive article, title, and link input
- show the draft package
- show task history, logs, and status
- trigger publish, pause, resume, and confirm-publish actions

### Agent Service

Responsibilities:

- system control plane
- task state machine
- coordinate content assembly, media processing, publishing execution, safety, and storage

Deployment:

- local standalone background process
- recommended stack: `Python`

Core Functions:

- create tasks and runs
- advance steps
- call the DeerFlow Adapter
- manage publishing execution
- handle failure, pause, and retry

### DeerFlow Adapter

Responsibilities:

- isolate DeerFlow 2
- handle framework input/output mapping

Deployment:

- internal module of `Agent Service`

Core Functions:

- analyze user input
- generate title, summary, and body structure
- output system-standard structures

### Content Pipeline

Responsibilities:

- own the path from content input to draft package

Deployment:

- internal module of `Agent Service`

Core Functions:

- input parsing
- theme and structure analysis
- title, summary, and body generation
- body-block shaping and draft-package assembly

### Media Asset Service

Responsibilities:

- manage in-body image assets and cover assets

Deployment:

- internal module of `Agent Service`

Core Functions:

- ingest user-supplied images
- extract article images from links
- generate template-based covers
- archive media assets

### Publishing Runtime

Responsibilities:

- actually operate the WeChat Official Account web backend

Deployment:

- local runtime module
- runs as a child module of `Agent Service`

Core Functions:

- open the editor entry
- fill title, summary, and body
- upload images
- set cover
- save draft

### Observation & Verification

Responsibilities:

- decide whether publishing actions succeeded

Deployment:

- cooperates in-process with `Publishing Runtime`

Core Functions:

- page screenshots
- OCR
- key-region detection
- write-result verification
- draft-save verification

### Safety Guard

Responsibilities:

- risk control and action governance

Deployment:

- internal module of `Agent Service`

Core Functions:

- action whitelist
- high-risk interception
- final-publish human confirmation
- page-drift pause
- retry circuit breaking

### Storage + Replay

Responsibilities:

- persist all state, screenshots, logs, draft assets, and execution evidence

Deployment:

- local `SQLite + filesystem`

Core Functions:

- store tasks, steps, content packages, actions, observations, and artifacts
- provide history inspection
- support execution replay

## Recommended Development Order

1. `Content Package Model`
2. `Storage + Replay`
3. `Content Pipeline`
4. `Publishing Runtime`
5. `Observation & Verification`
6. `Safety Guard`
7. `Desktop App`
8. `DeerFlow Adapter`

## Principles

- DeerFlow 2 is an enhancer, not the system foundation
- first make the content package and draft landing stable, then increase agent sophistication
- first build a stable loop, then expand channels
