# Project Overview

This page defines the overall direction of the project and the role of the wiki inside it.

## Purpose

The project is building a `macOS` resident desktop agent for content assembly and WeChat Official Account web publishing. Users provide an article, title, or source link through a lightweight app surface, and the agent assembles a publishable draft package and lands it into the WeChat web editor under controlled safety constraints.

## Current Positioning

The project is not:

- an unrestricted computer control system
- a pile of prompt-driven automation scripts
- an all-platform one-shot autopublisher

The project is:

- a resident local content-assembly and publishing agent product
- an execution system built around observability, pauseability, and replay
- a product engineering effort that studies `DeerFlow 2` as an orchestration layer

## Role Of The Wiki

The wiki is the persistent knowledge layer, not optional side documentation.

Stable conclusions from future discussions should be written back into the wiki instead of living only in chat history. Implementation work should start by reading the relevant wiki pages, and implementation findings that contradict the wiki should update the wiki.

## Current Baseline

- Platform: `macOS`
- Entry shape: `menu bar app plus hotkey-triggered lightweight panel`
- Initial domain: `content assembly and WeChat Official Account web draft publishing`
- MVP principle: `build a stable single-channel loop first, not a universal publishing agent`
- Design center of gravity: `content pipeline, publishing runtime, safety, storage, replay`

## Related Pages

- [Product Vision](./product-vision.md)
- [Architecture](./architecture.md)
- [MVP Roadmap](./roadmap-mvp.md)
- [Content Pipeline](./content-pipeline.md)
- [WeChat Publishing Workflow](./wechat-publishing-workflow.md)
