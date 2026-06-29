# Runtime And Safety

This page defines the minimum safety baseline for the content-publishing agent product.

## Purpose

The main risk in a content-publishing agent is not the model alone, but the publishing capabilities the model can invoke. This page constrains those capabilities.

## Current Decision

During the MVP stage, the system may control the WeChat web publishing flow only through a structured publishing-action whitelist.

Initial whitelist:

- `open_wechat_editor`
- `fill_title`
- `fill_summary`
- `fill_body_blocks`
- `upload_image`
- `insert_image`
- `set_cover`
- `save_draft`
- `wait`

## Prohibited By Default

The MVP forbids, by default:

- arbitrary shell command execution
- direct generation and execution of arbitrary scripts
- unrestricted filesystem modification
- automated login or anti-risk bypass
- automatic final publish
- repeated blind execution without post-checks

## Before/After Requirements

Every publishing action should have at least:

- a pre-action observation
- a structured action record
- a post-action observation
- a verification result
- persisted evidence

## Pause Conditions

The system should pause and wait for the user when any of the following happens:

- a high-risk action is reached
- the channel page changes unexpectedly or drifts
- repeated retries fail
- the observation result is low-confidence
- the expected result diverges clearly from the actual UI

## Human Takeover

Human takeover is part of the product capability, not a failure-only fallback. The system should support:

- pausing the current task
- allowing the user to manually handle the page or login state
- resuming later steps after explicit user confirmation

## Safety Principles

- the model never directly owns unrestricted machine power
- tool design matters more than prompt wording
- final publish always requires human confirmation
- observability and replay are part of risk control
