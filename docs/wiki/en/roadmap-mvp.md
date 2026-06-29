# MVP Roadmap

This page defines the MVP scope and delivery sequence.

## Purpose

Prevent the project from sliding immediately into an all-platform autopublishing agent.

## Current Decision

The MVP serves WeChat Official Account web draft publishing on `macOS` and prioritizes a stable single-channel closed loop.

## MVP Goals

Users should be able to:

- submit an article, title, or source link
- receive a publish-ready WeChat draft package
- let the system open the WeChat web editor and fill the content
- take over on failure or high-risk moments
- explicitly confirm before final publish
- inspect task history and execution evidence

## Initial Demo Tasks

- input an article and generate WeChat title, summary, body structure, and image suggestions
- extract usable images from an article link and assemble them into a publishable draft package
- generate a template-based cover and land it into the WeChat web editor
- save a WeChat draft and stop at the human-confirmation boundary

## Explicit Non-Goals

- Windows support
- multi-platform simultaneous publishing
- automatic final publish
- fully automated login and anti-risk circumvention
- unsupervised long-running autonomy

## Recommended Sequence

1. define the content input surface and task state flow
2. establish the canonical content package model
3. establish the image and cover asset handling flow
4. establish the WeChat web publishing action schema
5. establish the observation and verification loop
6. establish SQLite plus artifact persistence
7. integrate DeerFlow as the content orchestration layer
8. complete the WeChat draft landing loop

## Success Criteria

MVP success does not mean supporting many platforms. It means:

- reliably producing a usable draft package
- reliably landing it into the WeChat editor page
- having explicit failure boundaries
- preserving traceable execution evidence
- supporting later expansion to more channels
