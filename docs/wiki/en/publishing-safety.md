# Publishing Safety

This page defines the safety boundaries for content publishing scenarios.

## Purpose

Publishing systems carry higher risk than ordinary draft generation, so automation limits and human-confirmation boundaries must be explicit.

## Current Decision

During the MVP stage, the system must not complete final publish automatically. The automation endpoint is “draft landed and saved successfully.”

## Safety Boundaries

- final publish always requires human confirmation
- login automation is not a first-stage target
- anti-risk or verification flows are not automatically bypassed
- publishing failures must pause instead of blindly retrying

## Risk Events

The following are treated as high-risk events:

- account switching is detected
- abnormal popups or risk checks appear
- page structure diverges from expectations
- saved content is missing or badly misplaced
- any control that could trigger final publish enters the actionable path

## Governance Strategy

- high-risk actions must stop before confirmation
- publishing actions should preserve complete screenshot and log evidence
- the same failure should not be retried endlessly
