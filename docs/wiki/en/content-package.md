# Content Package

This page defines the internal canonical content package model.

## Purpose

Provide a stable middle layer between content assembly and publishing channels, instead of pushing raw article text directly into a specific platform.

## Current Decision

The content package is the system-standard pre-publishing object and should include at least:

- `title`
- `summary`
- `body_blocks`
- `images`
- `cover_image`
- `source_meta`
- `publishing_meta`

## Field Notes

### `title`

The final target title. Multiple candidates may exist internally, but the MVP uses one primary title.

### `summary`

Short text used for summary fields or intro areas in the publishing channel.

### `body_blocks`

Structured body blocks, not just plain text. They should support:

- paragraphs
- subheadings
- image insertion points
- ending summary blocks

### `images`

A set of in-body image candidates with source, role, and insertion guidance.

### `cover_image`

The cover image object. The MVP supports template-based cover generation.

### `source_meta`

Source information such as source link, input type, original title, and extraction time.

### `publishing_meta`

Publishing-related data that is not identical to the body itself, such as target channel, draft status, and human-confirmation state.

## Design Principles

- the content package is the platform-agnostic layer
- channel adapters should read from the content package, not from the raw input
- when new channels are added later, extend adapters before polluting the content package shape
