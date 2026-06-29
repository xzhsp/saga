# Glossary

This page defines the shared vocabulary used across the project.

## Agent

A software system that receives natural-language goals and makes planning and action decisions based on context.

## Desktop App

The visible product surface responsible for task input, state display, and user control.

## Agent Service

The local background service responsible for orchestration, state machines, and system coordination.

## DeerFlow Adapter

The integration layer between the internal project system and DeerFlow 2, used to isolate framework coupling.

## Publishing Runtime

The runtime layer that provides channel observation and controlled publishing-action execution.

## Safety Guard

The governance layer responsible for risk control, action filtering, confirmation policy, and retry circuit breaking.

## Observation

A snapshot of the current desktop or target window state, possibly including screenshots, OCR, window metadata, and change signals.

## Action

A structured, executable, auditable desktop operation.

## Verification

The process of judging whether an execution result matches the expectation.

## Artifact

A persisted file-based piece of evidence created during execution, such as screenshots, crops, or log fragments.
