# Interface Contracts

This page defines the key interface contracts for the MVP stage.

## Purpose

Provide explicit interface boundaries for implementation so modules do not couple through implicit assumptions.

## Current Decision

Interfaces are grouped into three levels:

- Desktop App <-> Agent Service
- internal Agent Service module interfaces
- Publishing Runtime action interfaces

## Desktop App <-> Agent Service

### `POST /tasks`

Purpose:

- create a content-to-publishing task

Request sketch:

```json
{
  "input_type": "article_text",
  "title_hint": "optional title",
  "content": "body content",
  "source_url": null
}
```

Response sketch:

```json
{
  "task_id": "task_001",
  "run_id": "run_001",
  "status": "created"
}
```

### `GET /tasks/{task_id}`

Purpose:

- query task state, draft-package state, and publishing state

### `POST /tasks/{task_id}/publish`

Purpose:

- trigger the draft-landing flow

### `POST /tasks/{task_id}/pause`

Purpose:

- pause the task

### `POST /tasks/{task_id}/resume`

Purpose:

- resume the task

### `POST /tasks/{task_id}/confirm_publish`

Purpose:

- reserved for explicit final-publish confirmation in a later stage

For the MVP, this endpoint may exist as a placeholder without actually clicking final publish.

## Internal Agent Service Interfaces

### `build_content_package(input_payload) -> ContentPackage`

Purpose:

- compile the input into the canonical content package

### `collect_media_assets(input_payload, content_package) -> MediaAssetBundle`

Purpose:

- process user images, extracted images, and template covers

### `plan_publish_steps(content_package) -> list[PublishStep]`

Purpose:

- generate the WeChat draft-landing steps

### `execute_publish_step(step, context) -> ActionResult`

Purpose:

- execute one publishing step

### `verify_publish_step(step, before_obs, after_obs) -> VerificationResult`

Purpose:

- verify whether a publishing step succeeded

## Publishing Runtime Action Interfaces

### `open_wechat_editor()`

Open the WeChat article editor page.

### `fill_title(title: str)`

Fill the title field.

### `fill_summary(summary: str)`

Fill the summary field.

### `fill_body_blocks(blocks: list[BodyBlock])`

Fill the body using structured body blocks.

### `upload_image(path: str) -> UploadedImage`

Upload a single image.

### `insert_image(uploaded_image, position_ref)`

Insert an uploaded image into a target body position.

### `set_cover(path: str)`

Set the cover image.

### `save_draft()`

Save the draft.

### `capture_observation() -> Observation`

Capture the current page observation.

## Core Return Objects

### `ContentPackage`

Should include at least:

- `title`
- `summary`
- `body_blocks`
- `images`
- `cover_image`
- `source_meta`
- `publishing_meta`

### `Observation`

Should include at least:

- `screenshot_path`
- `page_url`
- `page_state`
- `ocr_text`
- `detected_regions`

### `VerificationResult`

Should include at least:

- `status`
- `reason`
- `retryable`

Suggested `status` enum:

- `success`
- `retryable_failure`
- `hard_failure`
- `needs_human_confirmation`

## Interface Principles

- stabilize interfaces before making them rich
- pass structured objects between modules instead of loose text blobs
- Publishing Runtime must not consume raw user input directly; it should consume the canonical content package or structured actions
