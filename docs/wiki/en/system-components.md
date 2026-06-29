# System Components

This page refines the responsibility boundaries across system components.

## Purpose

Keep future implementation decomposed cleanly so that no single service or module carries content assembly, publishing execution, and safety governance all at once.

## Components

### Desktop App

Inputs:

- user content-input task
- state and event streams from Agent Service

Outputs:

- task submission
- user control events such as confirm publish, pause, resume, and stop

### Session Manager

A core internal submodule of `Agent Service`. Responsible for:

- task lifecycle
- content-assembly and publishing step advancement
- state persistence
- event synchronization with the UI

### Planner

Responsible for turning the user input into a bounded content-assembly and publishing plan.

Requirements:

- no unbounded long-horizon plans
- plans must remain observable, verifiable, and pausable

### Action Selector

Responsible for choosing the next content action or publishing action inside a step based on observation.

Requirements:

- output must match the internal action schema
- raw scripts or shell commands are not allowed outputs

### Content Assembler

Responsible for:

- title generation and rewriting
- summary generation
- body structuring
- draft-package assembly

Requirements:

- the result must enter the canonical content package
- it must not couple directly to channel-specific page fields

### Verifier

Responsible for judging whether a step reached its expected result based on before/after observation.

Requirements:

- outcomes must include at least: `success`, `retryable_failure`, `hard_failure`, `needs_human_confirmation`

### Observation Engine

Responsible for:

- web-page and key-region capture
- OCR
- page-structure change detection
- editor target-region candidate generation

### Publishing Executor

Responsible for executing controlled publishing actions:

- `open_wechat_editor`
- `fill_title`
- `fill_summary`
- `fill_body_blocks`
- `upload_image`
- `insert_image`
- `set_cover`
- `save_draft`
- `wait`

### Safety Policy Engine

Responsible for deciding, based on publishing action type, context, and risk rules, whether to:

- execute immediately
- request user confirmation
- pause the task
- block execution

## Decomposition Rules

- capabilities that can be tested independently should be isolated
- capabilities that may be replaced later should be hidden behind stable interfaces
- avoid premature decomposition into distributed services during the MVP stage
