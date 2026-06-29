# Media Assets

This page defines image and cover handling rules for the MVP stage.

## Purpose

Constrain image handling scope so the first stage does not collapse into a large generative-media pipeline.

## Current Decision

The MVP supports only three media sources:

1. user-supplied images
2. original images extracted from an article
3. template-based cover generation

## Priority

Recommended usage priority:

1. user-supplied images
2. extracted article images
3. template-based fallback cover

## Extraction Rules

When extracting images from an article link:

- images are treated as candidate assets only
- copyright suitability is not automatically guaranteed
- not every extracted image is assumed to be suitable for direct publishing
- source information must be retained

## Template Cover

The template cover is a fallback, not proof that the system already has strong automatic visual-design capability.

The MVP focus is:

- consistent size
- consistent text layout
- readable title rendering
- stable generation

## Explicit Non-Goals

- fully automatic AI image generation
- advanced aesthetic optimization
- automatic multi-size cover adaptation across many channels
