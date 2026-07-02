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

## Deferred Backlog: DeerFlow-Inspired Abstractions

Direct DeerFlow integration is dropped, and the self-authored harness is already in place. The list below captures other abstractions worth extracting from DeerFlow. Revisit only after **the main pipeline is stable and free of visible bugs**. This is a candidate pool, not a commitment.

Priority order:

1. **Plan as a First-Class Object** (★): promote the pipeline from a hard-coded step sequence to a structured `PublishPlan { steps: [...] }` that UI and middleware can consume.
2. **Streaming Event Bus** (★): `EventBusMiddleware` + SSE endpoint so the desktop app can show current-step progress in real time (natural fit for a resident agent).
3. **Prompt Template Registry** (★): evolve `SkillRegistry` into a full `PromptRegistry` (main template + skill fragments + variable injection) with template-level versioning.
4. **Plan Review Gate** (★): add an optional `plan_review` confirmation on top of `final_publish`, letting the user inspect and edit the draft before execution.
5. **Checkpoint / Resume** (★): introduce a `checkpoints` table so `retry_step` resumes from the latest checkpoint instead of restarting from step one.
6. **Role Split** (◐): break the Brain into Analyzer / Rewriter / Assembler, each independently swappable and evaluable. Reassess in Phase 3+.
7. **Reflection / Re-plan Node** (◐): on `retryable_failure`, give the Brain one chance to rewrite the step from observation. Postpone until real failure samples exist.
8. **Tool Binding per Role** (◐): scope tool sets to specific roles. Depends on the role split above.
9. RAG Provider Configuration (✗): no retrieval need in this project.
10. MCP External Tool Integration (✗): tool inventory is fixed; not needed for now.

Revisit triggers:

- pipeline runs cleanly on real WeChat Web for ≥ 1 week with no high-frequency regressions
- user requests indicate they cannot see progress or cannot intervene before execution
- or 3+ incidents of duplicated work caused by lack of checkpoints
