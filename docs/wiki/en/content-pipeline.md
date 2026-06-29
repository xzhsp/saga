# Content Pipeline

This page defines the processing pipeline from raw content input to a publish-ready draft package.

## Purpose

Ensure that content generation is not treated as a single loose model call, but as an observable, verifiable, and extensible pipeline.

## Current Decision

During the MVP stage, content assembly is divided into these steps:

1. input parsing
2. theme and structure analysis
3. title, summary, and body rewriting or expansion
4. image asset organization
5. cover generation
6. draft package assembly

## Input Types

Current supported inputs:

- full article text
- title plus summary-style instructions
- external article link

## Output Target

The pipeline outputs a canonical content package, not a direct publishing action. The content package should include at least:

- title
- summary
- body structure
- body content
- image list
- cover image
- publishing metadata

## Design Principles

- form the canonical content package before entering a publishing channel
- content assembly results must be previewable and editable
- images and cover handling should be modeled separately from body text

## Related Pages

- [Content Package](./content-package.md)
- [Media Assets](./media-assets.md)
- [WeChat Publishing Workflow](./wechat-publishing-workflow.md)
